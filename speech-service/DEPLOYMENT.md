# Speech 服务部署

Speech 在 `speech-service` 命名空间的 ARM64 节点 `orangepi5-max-server1` 运行。单副本应用以 `Recreate` 策略独占一个 `panghuer.top/rknpu` 资源。设备插件将同一加速器的 DRM 节点和 DMA 堆作为一组交给容器。客户端通过 ClusterIP 访问 `http://speech-service.speech-service.svc.cluster.local/v1`。调用方 Pod 使用 `speech-client=true` 标签并挂载 Bearer 凭据。网络策略关闭服务出站访问。[接口和音色说明](API.md)

[历史验收记录](VALIDATION.md) · [后续验证](NEXT_STEPS.md)

## 已核验的运行版本

2026-12-02 核对时，下列两个 Pod 都已就绪，实际运行摘要与工作负载注解相符。应用 Pod 内九个 `speech_service/*.py` 文件与主线提交 `a00e79d8754a7747d5ac62f0bc9c322704629237` 对应文件的 SHA256 全部相同。

| 组件 | 镜像源码提交 | 运行镜像摘要 |
| --- | --- | --- |
| Speech | `b7f3bb430e0710885f385fd4186f15d885c53f3b` | `sha256:631162274dfcf7e3a8cde1074736e13ca92a8bc086fecccae58b1d24a16f2280` |
| 通用设备插件 | `7626d567413ce3831e5ec99471dcdd3a9250cf81`（上游） | `sha256:72210a0df7998b715088bdadde7f325a7d81d01e3450b1f0aa3b4bb20473ae96` |

## 构建

在 RK3588 节点已准备好的 `speech-service` 目录运行构建。应用使用经过校验的 vendor 源码、RKNN 运行库、英语前端 wheel，以及 `.venv` 中的 ARM64 CPython 3.11 依赖快照。构建程序会校验这些输入。节点上的模型目录应同时包含 Kokoro bundle 和清单启用的八个中文音色，分别挂载到 `/models/kokoro-convonly-rk3588`、`/models/voices`。[构建输入](scripts/prepare_image.py) · [节点挂载清单](k8s.yaml)

```bash
PYTHON=.venv/bin/python3 SOURCE_REVISION="$(git rev-parse HEAD)" bash build.sh --push
```

重建设备插件时，在 Linux ARM64 构建机的受资源限制环境运行以下命令。脚本校验固定上游归档与 Go SDK，构建并推送 `rknpu-device-plugin:latest`，将实际镜像摘要写入 `.state/rknpu-device-plugin-build.json`。[构建脚本](scripts/build_device_plugin.py)

```bash
python3 scripts/build_device_plugin.py --root "$PWD"
```

## 渲染、发布和核验

在有 Bash、Python 3、PyYAML 6 和 kubectl 的部署环境设置以下变量。应用与插件分别使用各自推送后的仓库摘要和源码提交。在 `speech-service` 目录运行命令。两条渲染命令只向标准输出写入 Kubernetes List，可离线检查容器的 `:latest@sha256:…`、Pod 模板里的源码提交和摘要。

```bash
export SOURCE_REVISION SPEECH_IMAGE_DIGEST PLUGIN_SOURCE_REVISION PLUGIN_IMAGE_DIGEST
python3 scripts/render_k8s.py --component app \
  --source-revision "$SOURCE_REVISION" --image-digest "$SPEECH_IMAGE_DIGEST"
python3 scripts/render_k8s.py --component plugin \
  --source-revision "$PLUGIN_SOURCE_REVISION" --image-digest "$PLUGIN_IMAGE_DIGEST"
```

在发布窗口内对目标集群运行 `bash deploy.sh`。脚本使用现有 `speech-service-token` Secret，首次部署且该 Secret 缺失时在私有临时目录生成随机值。新客户端应通过既有凭据分发渠道挂载同一令牌。脚本在应用与插件的清单均通过服务端校验后先更新插件，等节点报告一个可分配的设备，再更新语音应用。两个工作负载就绪后分别读取 Pod 实际 `imageID`，与传入的镜像摘要比较。发布前应让共享节点上已准入的语音工作自然结束。[部署脚本](deploy.sh) · [运行镜像核验](scripts/verify_running_image.py)

回退使用上一版已核验的源码提交和镜像摘要运行同一部署入口。模型和音色由宿主目录提供，令牌由对应 Secret 提供。
