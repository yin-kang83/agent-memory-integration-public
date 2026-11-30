# 安装本地 Git 钩子

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install-hooks.ps1
```

作用：

```text
core.hooksPath = .githooks
pre-commit：阻止数据/密钥进入提交
pre-push：阻止向原始上游 yb-zhai/agent-memory 推送
```
