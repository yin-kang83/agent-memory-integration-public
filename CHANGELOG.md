# CHANGELOG

## 0.1.0

- 建立独立本地仓与私有远端
- 建立上游只读与 pre-push 防护
- 旁路记忆网关：
  - experience / preference / index 白名单
  - 禁止语义检查
  - 密钥/PII 脱敏
  - 后端故障降级
  - 确定性优先 reconcile
  - namespace 隔离
- InMemoryBackend / NullBackend / HttpMemoryBackend
- 12 项单元测试
- 本地试点报告
- CI（Python 3.10–3.12）

- 补充第三方引用与致谢（agent-memory / MIT；开源发布时保留）


- 增加第三方代码安全自检与上游 MCP 沙箱联调（HIGH=0，ok=true）

