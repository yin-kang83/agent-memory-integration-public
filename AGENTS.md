# AGENTS

## 铁律

1. **禁止向 `github.com/yb-zhai/agent-memory` 推送任何内容。**
2. 上游只作为只读参考；如克隆，remote 名必须为 `upstream` 且 **不设 push URL**。
3. 本仓 `origin` 只能是私有远端，不得是上游地址。
4. 推送前必须运行：

```powershell
powershell -NoProfile -File scripts/check-remotes.ps1
```

5. 记忆数据、密钥、客户数据、底稿、答案键不得入库。
6. 不得使用 `git push --all`、`git push --mirror`、`git push --force`。
7. 安装上游插件/脚本前先审查 `install.ps1`、MCP 配置和网络行为。

## 目录约定

```text
config/      MCP 与插件配置模板
docs/        接入边界/安全/上游说明
scripts/     检查与适配脚本
tests/       本地测试
```
