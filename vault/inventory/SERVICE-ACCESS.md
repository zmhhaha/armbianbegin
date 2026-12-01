# DSH、Hermes 和 Pi 的服务凭据

每个调用方与目标服务的组合使用独立的 Bearer Token，有效期默认 30 天。Video、Scientific
和 PPT 分别挂载本服务的凭据校验文件。DSH、Hermes 和 Pi 分别挂载自己的 Token，每个目标
服务一个文件。业务项目归属于 `service:dsh`、`service:hermes` 或 `service:pi`。

| Kubernetes Secret | 命名空间 | Key |
|---|---|---|
| `service-auth-credentials` | `video-workbench`、`scientific-agent`、`ppt-service` | `credentials.json` |
| `service-access` | `dsh-runners`、`hermes`、`pi` | `video-service`、`scientific-agent`、`ppt-service` |

服务端 Vault 路径为 `secret/service-auth/services/<service>`，保存凭据 ID、SHA-256 哈希、
过期时间、目标服务、读写权限和身份。调用端路径为 `secret/service-auth/callers/<caller>/<service>`，
External Secrets Operator 只读取当前发布的 `token` 属性。发放工具经标准输入写入 Vault，
命令输出只包含凭据 ID 和状态。

## 首次发放

在已登录的 Vault Pod 和对应命名空间可用后，从仓库根目录执行以下命令。

```bash
for service in video-service scientific-agent ppt-service; do
  for caller in dsh hermes pi; do
    python3 vault/scripts/service-access.py prepare "$service" "$caller"
  done
done

kubectl apply -f vault/inventory/service-auth-externalsecret.yaml
for namespace in video-workbench scientific-agent ppt-service; do
  kubectl -n "$namespace" wait externalsecret/service-auth-credentials --for=condition=Ready --timeout=360s
done

for service in video-service scientific-agent ppt-service; do
  for caller in dsh hermes pi; do
    python3 vault/scripts/service-access.py publish "$service" "$caller"
  done
done
for namespace in dsh-runners hermes pi; do
  kubectl -n "$namespace" wait externalsecret/service-access --for=condition=Ready --timeout=360s
done
```

容器应挂载完整 Secret 卷，并在每次调用前读取对应的 Token 文件。

## 轮换与撤销

先运行 `prepare`，服务端会同时接受未到期的旧凭据和新凭据。待服务端 Secret 更新后运行
`publish`。工具会确认新凭据已进入 Kubernetes Secret。若上一次操作中断，重试同一命令
会复用已准备的凭据。各命令使用 Vault KV 版本检查避免覆盖并发修改。

待调用端 Secret 和服务端挂载文件同步，并用调用方验证新凭据后，可用旧凭据的 ID 执行
撤销。撤销随服务端 Secret 更新生效，旧凭据也会在到期时自动失效。

```bash
python3 vault/scripts/service-access.py prepare scientific-agent dsh --days 30
python3 vault/scripts/service-access.py publish scientific-agent dsh
python3 vault/scripts/service-access.py revoke scientific-agent dsh "$OLD_CREDENTIAL_ID"
```

首次发放默认允许读写。发放和轮换时可传入 `--operations read` 生成只读凭据。轮换会
沿用上一枚已发布凭据的权限，除非显式指定。用 `disable scientific-agent dsh` 停用该身份在
目标服务的全部凭据，用 `enable scientific-agent dsh` 恢复尚未到期且未撤销的凭据。
