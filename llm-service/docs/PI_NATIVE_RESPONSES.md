# Pi 图片工具与 reasoning 历史的原生 Responses 转发

Pi 0.73 读取图片后，会将工具结果编码成 `function_call_output.output` 数组，包含文字说明和内嵌图片。原公共入口先将 Responses 历史转换为 Chat，再由原生上游适配器转回 Responses；Chat 的工具结果不能表达图片，这条路径会拒绝第二次模型请求。assistant 的 `phase` 也不应在原生上游路径中消失。

历史回放与顶层生成设置分别校验。视频 Pi 可在解析到 `custom` 的可信原生 Responses 路由上指定 `reasoning.effort`。网关把应用别名 `ultra` 和原生值 `max` 均作为 `max` 发送，保留上游返回的实际档位。省略时沿用原请求。其他 reasoning 设置、`include` 和 `parallel_tool_calls` 仍不开放。

后续 Pi 真实候选还观察到：即使客户端未请求 reasoning，原生上游仍可能返回 reasoning 输出项，Pi 将其保存为 thinking signature 并在下一轮完整回放。它属于已有历史数据，不是新增顶层 reasoning 生成设置。丢弃它会改变上下文；不接受它则会在前置校验中拒绝后续请求。

## 请求与路由

出站协议取自选定别名的不可变 `wire_api`，不根据模型名或供应商名推断。`responses` 路由直接发送受限原生 body，独立保留 `input`、`instructions`、函数工具定义、`tool_choice`、生成参数，以及 SDK 可空字段。配置中的模型覆盖请求别名，`store` 固定为 `false`；配置 defaults 仍转换并合并，显式公共参数优先。

支持的历史包括消息、`function_call` 和 `function_call_output`。assistant 的 `phase` 仅接受空值、`commentary` 或 `final_answer`；工具结果必须引用同一请求中此前出现的调用 ID。工具结果可以是字符串，或包含以下两类项的数组：

```json
[
  {"type": "input_text", "text": "Image read from preview.png"},
  {"type": "input_image", "image_url": "data:image/png;base64,iVBORw0KGgo=", "detail": "auto"}
]
```

示例只演示协议结构，图片数据不是可用于真实视觉验收的完整图片。工具图片的媒体类型限定为 PNG、JPEG、WebP；detail 使用协议有限值。工具图片只能内嵌，不能以 URL 或文件 ID 引用。既有 user 消息的图片 URL 支持保持原契约，网关不自行请求图片 URL。每条消息内容及工具结果数组限定为 1–200 项，历史限定为 1–200 项，并计入档位消息数上限。未知项、远程会话/响应/文件引用、托管工具、非空工具 namespace 和非空 annotations 继续拒绝。

原生历史另允许受限 `type: reasoning` 项，其字段仅包括 `id`、`status`、`summary`、`content` 和 `encrypted_content`。summary 只允许 `{type: summary_text, text: string}`，content 只允许 `{type: reasoning_text, text: string}`，各至多 200 项；允许协议可空字段及空数组，内容按收到的字段原样回放。加密内容只允许非空不透明字符串或空值，不解析、不打印、不当作指令。仅有 ID、全部数据字段缺失/为空值的引用不接受；未知字段、URL、文件、工具或其他嵌套项拒绝。reasoning 项也计入 tier 历史项数，不转换为用户文字或回答正文。

`chat_completions` 路由继续走既有适配器。文本工具结果可转换；图片工具结果和 reasoning 历史在请求上游之前返回 400，不删图片、不删 reasoning、不改角色、不转换为其他消息。

## 公共策略

原生分支仍通过同一个 `_complete` 路径执行调用方认证、别名/tier 校验、合并参数上限、消息数限制、每调用方限流、路由版本标记及请求/用量统计。原生历史的单独文本视图只用于这些检查，不作为出站历史。

检测扫描原始 user 文字，包含 typed `input_text`。spotlight 只包装 user 文字，并把防护声明和 canary 附加到 `instructions`；工具结果、图片、reasoning、assistant phase 和调用 ID 不改写。非流式 Responses 的 canary 检查覆盖全部输出项，包括工具参数与 reasoning 摘要；流式继续复用原有逐块检查与截断。输出协议校验、已知代理 metadata 清理、失败流处理及路由记账保持共用。

## 验证和发布边界

在 `llm-service` 目录运行：

```bash
python -m unittest discover -s tests
```

原 125 项测试和新增 11 项 Pi HTTP 回归曾完整通过，共 136 项；随后补充 user 图片 URL 保持既有契约、数组边界/畸形值和 defaults 不变性检查，新增 Pi 回归共 12 项，针对这些更新单独运行并通过。原 native 请求测试的断言改为检查独立 `instructions` 和原始 `input`，反映这次有意修复的保真行为。`git diff --check` 通过。

reasoning 历史补丁再增加 4 项 HTTP 回归；当前 Pi 专项 16 项全部通过，涵盖原生流式/非流式原样回放、字段边界、Chat 拒绝、spotlight 不改写、tier 计数和 reasoning 摘要 canary 拒绝。用例只包含合成摘要与合成签名；没有读取或打印真实模型正文、密文或上游凭据。

此前 Hermes 扩展测试草稿保留在 `tests/test_native_responses_api.py.deferred`，不参与 unittest 自动收集，不属于本次补丁的实现范围。此记录仅表示本地验证；没有执行真实模型调用或部署共享 llm-service，线上 Pi PPT 图片复核仍须后续验收。
