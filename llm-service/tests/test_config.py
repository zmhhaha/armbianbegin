import copy
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1]))
from config import Alias, ConfigError, load_config
from upstream import _payload


class RoutingConfigTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((Path(__file__).parents[1] / 'config.example.json').read_text())

    def load(self, data=None, **env):
        values = {'LLM_ALIASES': json.dumps(self.data if data is None else data),
                  'CUSTOM_API_KEY': 'test', 'DEEPSEEK_API_KEY': 'test', 'LLM_GUARD': '', **env}
        with patch.dict(os.environ, values):
            return load_config()[0]

    def test_switch_changes_stable_routes_not_fixed_routes(self):
        before = self.load()
        self.data['active_upstream'] = 'deepseek'
        after = self.load()
        for tier in ('guarded', 'trusted'):
            a, b = before['llm-'+tier], after['llm-'+tier]
            self.assertEqual((a.upstream, b.upstream), ('custom', 'deepseek'))
            self.assertEqual((a.tier, b.tier), (tier, tier))
            self.assertNotEqual(a.revision, b.revision)
            self.assertEqual(before['custom-'+tier], after['custom-'+tier])
            for route in (a, before['custom-'+tier], after['custom-'+tier]):
                self.assertEqual(_payload(route, [], {})['model'], 'gpt-6.3-astra')

    def test_model_read_timeout_defaults_and_explicit_short_override(self):
        for route in self.data['routes'].values():
            route.pop('timeout_seconds')
        self.assertTrue(all(alias.timeout_seconds == 600 for alias in self.load().values()))
        self.data['routes']['llm-guarded']['timeout_seconds'] = 2.5
        self.data['routes']['llm-trusted']['timeout_seconds'] = 120
        loaded = self.load()
        self.assertEqual(loaded['llm-guarded'].timeout_seconds, 2.5)
        self.assertEqual(loaded['llm-trusted'].timeout_seconds, 120)
        direct = Alias(name='test', provider='custom', base_url='https://provider.invalid/v1',
                       model='test-model', api_key_env='CUSTOM_API_KEY')
        self.assertEqual(direct.timeout_seconds, 600)

    def test_one_hour_read_timeout_is_explicit_and_scoped_to_one_route(self):
        before = self.load()
        for seconds in (600, 600.5, 3600):
            with self.subTest(seconds=seconds):
                self.data['routes']['llm-trusted']['timeout_seconds'] = seconds
                loaded = self.load()
                self.assertEqual(loaded['llm-trusted'].timeout_seconds, seconds)
                self.assertEqual(loaded['llm-trusted'].max_retries, before['llm-trusted'].max_retries)
                for name in loaded.keys() - {'llm-trusted'}:
                    self.assertEqual(loaded[name], before[name])
                if seconds != before['llm-trusted'].timeout_seconds:
                    self.assertNotEqual(loaded['llm-trusted'].revision, before['llm-trusted'].revision)

    def test_deployment_render_preserves_the_single_extended_learning_route(self):
        service = Path(__file__).parents[1]
        env = dict(os.environ)
        env.pop('UPSTREAM', None)
        rendered = subprocess.check_output([
            sys.executable, str(service / 'render-deploy.py'), '--image',
            'registry.invalid/llm-service:latest@sha256:' + '0' * 64,
        ], text=True, env=env)
        lines = rendered.splitlines()
        start = lines.index('  LLM_ALIASES: |') + 1
        body = []
        for line in lines[start:]:
            if not line.startswith('    '):
                break
            body.append(line[4:])
        deployed = json.loads('\n'.join(body))
        self.assertEqual(deployed, self.data)
        routes = self.load(deployed)
        for name, alias in routes.items():
            self.assertEqual(alias.timeout_seconds, 3600 if name == 'llm-trusted' else 600, name)

    def test_read_timeout_stays_finite_and_bounded_to_one_hour(self):
        for seconds in (3600.001, 3601, 0, -1, True, False, None, '3600',
                        float('nan'), float('inf'), -float('inf')):
            with self.subTest(seconds=seconds):
                self.data['routes']['llm-trusted']['timeout_seconds'] = seconds
                with self.assertRaises(ConfigError):
                    self.load()

    def test_rejects_old_missing_unknown_version_and_unknown_reference(self):
        cases = [{'aliases': {}}, {**self.data, 'version': 1}, {**self.data, 'version': 3},
                 {k:v for k,v in self.data.items() if k != 'version'},
                 {**self.data, 'aliases': {}}, {**self.data, 'active_upstream': 'absent'}]
        for data in cases:
            with self.subTest(data=data), self.assertRaises(ConfigError): self.load(data)
        self.data['routes']['llm-guarded']['upstream'] = 'missing'
        with self.assertRaises(ConfigError): self.load()

    def test_active_credentials_required_reserved_credentials_optional(self):
        self.load(OPENAI_API_KEY='')
        with self.assertRaises(ConfigError): self.load(CUSTOM_API_KEY='')

    def test_snapshot_and_nested_defaults_are_immutable(self):
        self.data['routes']['llm-trusted']['defaults'] = {'response_format': {'type': 'json_object'}}
        routes = self.load()
        with self.assertRaises(TypeError): routes['x'] = routes['llm-trusted']
        with self.assertRaises(TypeError): routes['llm-trusted'].defaults['response_format']['type'] = 'text'
        body = _payload(routes['llm-trusted'], [], {})
        body['text']['format']['type'] = 'text'
        self.assertEqual(routes['llm-trusted'].defaults['response_format']['type'], 'json_object')

    def test_protocol_is_per_upstream_and_switches_with_active_route(self):
        before = self.load()
        self.assertEqual(before['llm-trusted'].wire_api, 'responses')
        self.assertTrue(before['custom-trusted'].request_url.endswith('/responses'))
        self.assertEqual(before['deepseek-trusted'].wire_api, 'chat_completions')
        self.data['active_upstream'] = 'deepseek'
        after = self.load()
        self.assertEqual(after['llm-trusted'].wire_api, 'chat_completions')
        self.assertTrue(after['llm-trusted'].request_url.endswith('/chat/completions'))
        self.assertEqual(before['deepseek-trusted'].revision, after['deepseek-trusted'].revision)

    def test_custom_protocol_change_does_not_change_deepseek_revision(self):
        before = self.load()
        self.data['upstreams']['custom']['wire_api'] = 'chat_completions'
        after = self.load()
        self.assertNotEqual(before['custom-trusted'].revision, after['custom-trusted'].revision)
        self.assertEqual(before['deepseek-trusted'].revision, after['deepseek-trusted'].revision)

    def test_rejects_unknown_protocol_and_unsupported_responses_defaults(self):
        for value in ('other', None, {}, []):
            data = copy.deepcopy(self.data)
            data['upstreams']['custom']['wire_api'] = value
            with self.subTest(value=value), self.assertRaises(ConfigError): self.load(data)
        self.data['routes']['llm-trusted']['defaults'] = {'n': 2}
        with self.assertRaises(ConfigError): self.load()

    def test_defaults_cannot_escape_tier_or_redirect_upstream(self):
        for defaults in ({'tools': [{}]}, {'max_tokens': 2049}, {'temperature': -1}, {'api_key': 'bad'}):
            self.data['routes']['llm-guarded']['defaults'] = defaults
            with self.subTest(defaults=defaults), self.assertRaises(ConfigError): self.load()

    def test_revision_tracks_guard_but_not_secret_rotation(self):
        before = self.load()['llm-guarded'].revision
        self.assertEqual(before, self.load(CUSTOM_API_KEY='rotated')['llm-guarded'].revision)
        self.assertNotEqual(before, self.load(LLM_GUARD='{"detection":"reject"}')['llm-guarded'].revision)

    def test_malformed_and_duplicate_json(self):
        for raw in ('{', '{"version":2,"version":2}', '[]'):
            with patch.dict(os.environ, {'LLM_ALIASES': raw}), self.assertRaises(ConfigError): load_config()

    def test_unknown_fields_bad_numbers_and_tier(self):
        for field, value in [('tier', 'admin'), ('timeout_seconds', -1), ('headers', {})]:
            data = copy.deepcopy(self.data)
            data['routes']['llm-guarded'][field] = value
            with self.subTest(field=field), self.assertRaises(ConfigError): self.load(data)
