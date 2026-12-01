"""Manage service credentials through the Vault pod."""

import argparse
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
import secrets
import subprocess
import sys


NAMESPACES = {
    'video-service': 'video-workbench',
    'scientific-agent': 'scientific-agent',
    'ppt-service': 'ppt-service',
}
PRINCIPALS = {
    'dsh': {'subject': 'service:dsh', 'username': 'dsh', 'display_name': 'DSH', 'enabled': True},
    'hermes': {'subject': 'service:hermes', 'username': 'hermes', 'display_name': 'Hermes', 'enabled': True},
    'pi': {'subject': 'service:pi', 'username': 'pi', 'display_name': 'Pi', 'enabled': True},
}
OPERATIONS = ('read', 'write')


class ProvisionError(Exception):
    pass


class Vault:
    def __init__(self, kubeconfig):
        self.kubectl = ['kubectl', *(['--kubeconfig', kubeconfig] if kubeconfig else [])]

    def command(self, args, *, context, payload=None, allow_missing=False):
        response = subprocess.run(self.kubectl + args, input=payload, capture_output=True,
                                  check=False, timeout=30)
        if response.returncode == 0:
            return response.stdout
        if allow_missing and b'no value found at ' in response.stderr.lower():
            return None
        if b'check-and-set parameter did not match' in response.stderr.lower():
            raise ProvisionError(f'{context}: Vault version changed. Re-run the command.')
        raise ProvisionError(f'{context}: command failed. Check connectivity and permissions.')

    def read(self, path):
        result = self.command(['-n', 'vault', 'exec', 'vault-0', '--',
                               'vault', 'kv', 'get', '-format=json', path],
                              context=f'Read {path}', allow_missing=True)
        if result is None:
            return 0, {}
        record = json.loads(result)['data']
        return record['metadata']['version'], record['data']

    def write(self, path, version, data):
        self.command(['-n', 'vault', 'exec', '-i', 'vault-0', '--',
                      'vault', 'kv', 'put', f'-cas={version}', path, '-'],
                     context=f'Write {path}', payload=json.dumps(data).encode('utf-8'))

    def projected_registry(self, service):
        result = self.command(['-n', NAMESPACES[service], 'get',
                               'secret', 'service-auth-credentials', '-o', 'json'],
                              context=f'Read projected {service} credential registry')
        encoded = json.loads(result)['data']['credentials.json']
        return json.loads(base64.b64decode(encoded, validate=True))


def paths(service, caller):
    return f'secret/service-auth/services/{service}', f'secret/service-auth/callers/{caller}/{service}'


def expires(entry):
    value = datetime.fromisoformat(entry['expires_at'])
    if value.tzinfo is None:
        raise ValueError('expiration must include a timezone')
    return value


def server_registry(data):
    if not data:
        return {'version': 1, 'principals': {}, 'credentials': []}
    registry = json.loads(data['credentials.json'])
    if (not isinstance(registry, dict) or set(registry) != {'version', 'principals', 'credentials'}
            or registry['version'] != 1 or not isinstance(registry['principals'], dict)
            or not isinstance(registry['credentials'], list)):
        raise ProvisionError('Vault credential registry has an unsupported format.')
    return registry


def registry_entry(service, caller, pending):
    return {
        'id': pending['id'],
        'principal': caller,
        'token_hash': hashlib.sha256(pending['token'].encode('utf-8')).hexdigest(),
        'expires_at': pending['expires_at'],
        'services': [service],
        'operations': pending['operations'],
    }


def prepare(vault, service, caller, days, operations=None):
    server_path, caller_path = paths(service, caller)
    caller_version, caller_data = vault.read(caller_path)
    pending = caller_data.get('pending')
    now = datetime.now(timezone.utc)
    operations = list(dict.fromkeys(operations)) if operations else None
    if pending is None or expires(pending) <= now:
        pending = {
            'id': f'{caller}-{secrets.token_hex(12)}',
            'token': secrets.token_urlsafe(32),
            'expires_at': (now + timedelta(days=days)).isoformat(timespec='seconds'),
            'operations': operations or caller_data.get('operations', list(OPERATIONS)),
        }
        vault.write(caller_path, caller_version, {**caller_data, 'pending': pending})
    elif operations is not None and set(operations) != set(pending['operations']):
        raise ProvisionError('A pending credential already has different operation permissions.')

    server_version, server_data = vault.read(server_path)
    registry = server_registry(server_data)
    entry = registry_entry(service, caller, pending)
    existing = next((item for item in registry['credentials'] if item['id'] == entry['id']), None)
    if existing is not None and existing != entry:
        raise ProvisionError('Vault contains a different entry with the pending credential ID.')
    if existing is None:
        credentials = [item for item in registry['credentials'] if expires(item) > now]
        if len(credentials) >= 512:
            raise ProvisionError('The service registry is full. Revoke unused credentials first.')
        registry['principals'].setdefault(caller, PRINCIPALS[caller])
        registry['credentials'] = [*credentials, entry]
        vault.write(server_path, server_version, {'credentials.json': json.dumps(registry)})
    return f'Prepared {service}/{caller} credential {entry["id"]} through {entry["expires_at"]}.'


def publish(vault, service, caller):
    server_path, caller_path = paths(service, caller)
    caller_version, caller_data = vault.read(caller_path)
    pending = caller_data.get('pending')
    if pending is None:
        if 'active_id' in caller_data:
            return f'{service}/{caller} already publishes credential {caller_data["active_id"]}.'
        raise ProvisionError('Prepare a credential before publishing it.')
    if expires(pending) <= datetime.now(timezone.utc):
        raise ProvisionError('The pending credential expired. Prepare a new credential.')
    entry = registry_entry(service, caller, pending)
    _, server_data = vault.read(server_path)
    if entry not in server_registry(server_data)['credentials']:
        raise ProvisionError('Pending credential is missing from Vault registry. Re-run prepare.')
    if entry not in vault.projected_registry(service)['credentials']:
        raise ProvisionError('Await the service-side ESO sync before publishing.')
    caller_data.pop('pending')
    previous = caller_data.get('active_id')
    caller_data.update(token=pending['token'], active_id=pending['id'], operations=pending['operations'])
    vault.write(caller_path, caller_version, caller_data)
    retired = f' Previous credential: {previous}.' if previous else ''
    return f'Published {service}/{caller} credential {entry["id"]}.{retired}'


def revoke(vault, service, caller, credential_id):
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,127}', credential_id):
        raise ProvisionError('Invalid credential ID.')
    server_path, _ = paths(service, caller)
    server_version, server_data = vault.read(server_path)
    registry = server_registry(server_data)
    credentials = registry['credentials']
    remaining = [entry for entry in credentials
                 if (entry['principal'], entry['id']) != (caller, credential_id)]
    if len(remaining) == len(credentials):
        return f'{service}/{caller} credential {credential_id} is already absent.'
    registry['credentials'] = remaining
    vault.write(server_path, server_version, {'credentials.json': json.dumps(registry)})
    return f'Revoked {service}/{caller} credential {credential_id}.'


def set_enabled(vault, service, caller, enabled):
    server_path, _ = paths(service, caller)
    server_version, server_data = vault.read(server_path)
    registry = server_registry(server_data)
    principal = registry['principals'].get(caller)
    if principal is None:
        raise ProvisionError('Prepare a credential before changing the principal status.')
    if principal.get('enabled', True) != enabled:
        principal['enabled'] = enabled
        vault.write(server_path, server_version, {'credentials.json': json.dumps(registry)})
    state = 'Enabled' if enabled else 'Disabled'
    return f'{state} {service}/{caller}.'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kubeconfig', help='use this kubeconfig instead of the kubectl default')
    actions = parser.add_subparsers(dest='action', required=True)
    for action in ('prepare', 'publish', 'revoke', 'enable', 'disable'):
        command = actions.add_parser(action)
        command.add_argument('service', choices=NAMESPACES)
        command.add_argument('caller', choices=PRINCIPALS)
        if action == 'prepare':
            command.add_argument('--days', type=int, default=30)
            command.add_argument('--operations', nargs='+', choices=OPERATIONS,
                                 help='default to the current operations, or read and write for initial issue')
        if action == 'revoke':
            command.add_argument('credential_id')
    args = parser.parse_args()
    vault = Vault(args.kubeconfig)
    try:
        if args.action == 'prepare':
            if not 1 <= args.days <= 365:
                raise ProvisionError('Credential lifetime must be between 1 and 365 days.')
            result = prepare(vault, args.service, args.caller, args.days, args.operations)
        elif args.action == 'publish':
            result = publish(vault, args.service, args.caller)
        elif args.action == 'revoke':
            result = revoke(vault, args.service, args.caller, args.credential_id)
        else:
            result = set_enabled(vault, args.service, args.caller, args.action == 'enable')
    except ProvisionError as exc:
        print(exc, file=sys.stderr)
        return 1
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError):
        print('Could not process the Vault or Kubernetes credential data.', file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
