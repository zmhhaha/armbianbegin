# Static 资源管理

本目录区分公开资源和仅供 Pod 使用的运行依赖。主节点 `arm-cluster-master` 上的源目录为
`/root/armbianbegin/static_resource`。渲染器只读挂载所需的字体，不必为每个任务下载字体。
`main-portal` 的 `init-static` Job 只读挂载源目录，将下列文件发布到
`static-files` PVC（CephFS，50Mi），由 Portal 从 `/www/static` 提供访问。

- 根目录 `*.jpg`：收款码、Logo 等，原地址不变，如 `https://panghuer.top/static/logo.jpg`。
- `fonts/<sha256>/NotoSansCJK-Regular.ttc` 和同级 `LICENSE`：Noto Sans CJK 字体及 SIL OFL 授权。

同步不递归复制整个仓库，也不清除既有文件。更换字体时，按新文件的 SHA-256 新建目录，
同时更新 `deploy.sh`、`k8s/static-pvc.yaml` 与渲染端的摘要，不能在旧路径覆盖为其他版本。
增加版本前需核对 PVC 容量。

## 动画渲染器

先同步静态资源，再为 `video-animation-creation` 的部署生成器启用 `--shared-cjk-font`。
该选项设置 `VIDEO_ANIMATION_SHARED_FONT=1`，仅把上述固定字体文件按原绝对路径只读挂载
到执行器。子渲染容器断网运行，直接只读挂载主节点上的同一文件，不依赖 Portal 请求。
因此静态站点发布成功后，主节点上的源文件也必须保留，且应允许 UID 10001 读取。

新任务只保存固定摘要引用，旧任务保留原字体也能回放。离线验收需提供同一路径的可信
字体。回滚到不支持引用的版本或取消挂载前，须先按摘要为使用引用的任务恢复原字体文件。

### 仅供 Pod 使用的运行依赖

主节点的 `runtime/animation-creation/v1/` 由运维从现有已准入资产单独准备，不提交到 Git。
`deploy.sh` 不同步该目录，`init-static` 不将其复制到 PVC，Portal 不对外发布。
启用 `--shared-cjk-font --shared-render-assets` 前，确认下列六个普通文件与准入摘要一致：

- `gsap.min.js`、`three.module.min.js`、`three.LICENSE.txt`
- `anime.esm.min.js`、`animejs.LICENSE.txt`、`anime_timeline.mjs`

执行器主容器按文件以只读 `subPath` 挂载到 `/assets/`，设置 `--assets-dir /assets`。
`/assets/NotoSansCJK-Regular.ttc` 复用已有的字体文件卷，不在运行目录另存一份字体。
不要使用软链接或硬链接；替换运行依赖后须重建 Pod 并复核准入。

## 同步与验证

在主节点的仓库更新后执行。脚本使用 `KUBECONFIG`（默认
`/etc/kubernetes/super-admin.conf`），校验字体后重建同步 Job 并等待完成。
异机执行还需要能通过 SSH 连接主节点、两端安装 rsync，并能访问集群。

```bash
cd /root/armbianbegin
bash static_resource/deploy.sh

sha=b76b0433203017ca80401b2ee0dd69350349871c4b19d504c34dbdd80541690a
base=https://panghuer.top/static
curl -fsSI "$base/logo.jpg"
curl -fsSI "$base/fonts/$sha/LICENSE"
curl -fsS "$base/fonts/$sha/NotoSansCJK-Regular.ttc" | sha256sum
# 输出应与 $sha 完全一致
```
