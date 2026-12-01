# PPT 工作台：登录配置与部署

PPT 部署在 `ppt-service`，公开地址为 **https://ppt-service.panghuer.top**。
浏览器通过共享 Casdoor 应用登录。OAuth2 Proxy 把用户的稳定 `sub`
交给同 Pod 的 PPT 网站。网站使用配置中的 issuer 与该 subject 确定项目归属。
DSH 和 Hermes 可以使用各自的 Bearer 凭据访问同一域名下的 `/api/`。

## 配置来源

| 内容 | 唯一配置来源 |
| --- | --- |
| Casdoor issuer、client ID、回调、代理/API 认证参数 | [ppt-proxy-configmap.yaml](ppt-proxy-configmap.yaml) |
| 生成填写后的公开配置 | [configure-ppt.py](configure-ppt.py) |
| 到集群内 Casdoor HTTPS 的网络许可 | [ppt-oidc-egress.yaml](ppt-oidc-egress.yaml) |
| 登录与数据库凭据的 Vault/ESO 映射 | [Vault 配置](../../vault/inventory/PPT-SERVICE.md) |
| VPS Nginx/frpc 入口与公网 DNS | [VPS 配置](../../vps/PPT.md) |
| 可选 Cloudflare Tunnel 入口 | [Cloudflare 配置](../../cloudflare-tunnel/PPT.md) |
| 网站构建、数据库、PVC 和回滚 | [业务部署说明](../../panghu_agent/ppt_service/deploy/k8s/README.md) |
| Agent 执行后端 | [Agent 部署说明](../../panghu_agent/ppt_service/deploy/agent/README.md) |

`ppt-oidc` 提供 OAuth2 Proxy 的公开客户端配置。`ppt-auth` 提供网站使用的
`SERVICE_AUTH_ISSUER` 和 `ALLOWED_ORIGINS`。代理在转发浏览器请求时注入
`X-Forwarded-User`，网站核对回环连接和浏览器写入的 Origin、CSRF。

## Casdoor 与机器凭据

共享应用为 `admin/panghu-suite`，回调地址为
`https://ppt-service.panghuer.top/oauth2/callback`，申请 `openid email profile`。
测试环境可用 `configure-ppt.py --client-id <id> --output <文件>` 设置自己的客户端 ID。

机器凭据的验证配置由 ESO 从 `secret/service-auth/services/ppt-service` 同步到
网站的只读文件。每个凭据记录目标服务、读写权限和有效期。机器账号拥有独立的项目空间。

公网请求经 VPS/nginx 和 FRP 到统一入口。浏览器分支连到 PPT OAuth 的 4180，
机器 API 分支连到 PPT 应用的 8000。OAuth 代理访问 `https://auth.panghuer.top`
完成授权码交换。

## 服务器发布

应用源码先 Git 提交和推送，再由 Linux ARM64 服务器获取准确提交。构建、推送使用 `latest`，
发布绑定 `latest@sha256`，在镜像标签和部署注解中记录 Git revision。

```sh
cd <仓库目录>/panghu_agent/ppt_service
bash build.sh
```

首次部署或常规部署入口及前置条件见 [服务器部署说明](../../panghu_agent/ppt_service/deploy/k8s/README.md)。
修改公开 OAuth ConfigMap 后，滚动网站 Pod 使代理重读配置。

## 部署后验证

- 未登录访问 `/` 会跳转到 Casdoor，匿名访问 `/api/v1/me` 返回 401。
- 登录后检查 `/api/v1/me` 的 subject、项目列表和浏览器写操作。
- 浏览器写操作要求 `https://ppt-service.panghuer.top` 作为 Origin，并提交匹配当前身份的 CSRF Token。
- DSH 和 Hermes 用各自的 Bearer 凭据读取 `/api/v1/me`，核对独立的 `service:*` subject 和项目列表。
- `__Host-ppt` Cookie 使用 Secure、HttpOnly、Path=/ 和 SameSite=Lax。`/oauth2/sign_out` 清除本地代理会话。

开放反馈使用不代表完整制稿质量已验收。当前 Agent 后端已启用；之前的完整流程受上游模型
`response.failed` 阻塞，制稿/修改/下载及 PowerPoint 完整验收仍须按实际结果记录。
