# agent-memory-integration

`agent-memory` 的旁路记忆适配层：**只做辅助经验记忆，不进入确定性执行链**。

## 状态

```text
阶段：内部试点
仓库：私有
开源：暂不，满足 checklist 后再评估
```

## 上游

```text
https://github.com/yb-zhai/agent-memory
MIT
```

只读参考，**禁止向该地址推送任何内容**。

## 快速开始

```python
import sys
sys.path.insert(0, "src")

from agent_memory_integration import InMemoryBackend, MemoryGateway

gw = MemoryGateway(InMemoryBackend())
gw.remember("finwiki", "experience", "长投处置先核对比例", tags=["长投"])
r = gw.recall("finwiki", "长投")
print(gw.render_hints(r))
```

## 硬边界

```text
只写 experience / preference / index
不写答案键、底稿、断言、审计结论、客户数据、凭据
召回 trust=untrusted、usage=hint_only
后端故障降级，主流程继续
记忆与确定性结果冲突 -> 确定性优先
记忆不进入数值计算与断言判定
```

## 目录

```text
src/agent_memory_integration/
  gateway.py      网关：写入校验、召回包装、确定性优先
  backends.py     Null / InMemory / HTTP / MCP stdio
  models.py       记录契约与白名单
tests/            16 项单元测试（含安全扫描、真实 MCP 联调）
examples/         最小演示
scripts/pilot.py  本地合成试点
docs/             接入边界、安全、融合、试点、开源清单
```

## 测试

```bash
python -m unittest discover -s tests -v
```

## 试点

```bash
python scripts/pilot.py --count 5000 --queries 100
```

本机结果见 `docs/试点报告.md`。

## 沙箱联调

已在本机沙箱跑通上游 MCP：

```text
Node v24.21.0（DSH 内置）
nebula-memory-mcp 1.2.1
临时数据目录
initialize / tools/list / remember / recall
结果：ok=true
```

见 `docs/沙箱运行.md`。

## 安全自检

复制第三方代码前必须：

```powershell
python scripts/security_check.py --target <目录> --output var/security-scan.json
```

规则见 `docs/复制与安全自检.md`。

## 远端

```text
origin：https://gitee.com/yin-kang83/agent-memory-integration（private）
upstream remote：不添加
```

## 推送防护

```text
.githooks/pre-push：命中原始上游地址直接拒绝
.githooks/pre-commit：阻止数据/密钥入库
scripts/check-remotes.ps1：推送前检查
```

## 引用与致谢

本项目参考并对接：

```text
agent-memory / Nebula Memory
作者：yb-zhai
仓库：https://github.com/yb-zhai/agent-memory
许可证：MIT
参考版本：main @ 3bb0c43（2026-11-24）
```

本仓不是该项目的 fork，未复制其源码，也未向其推送任何内容。

说明：MIT **允许**复制/修改/分发；本仓选择独立实现、不设 upstream remote、不向上游推送，属于工程与安全选择，不是许可证限制。上游作者的贡献应被明确肯定。

开源发布时必须保留：

```text
LICENSE
NOTICE
THIRD_PARTY_NOTICES.md
docs/引用与致谢.md
```

详细范围见 `THIRD_PARTY_NOTICES.md`。

## 许可

MIT；上游来源见 `NOTICE` 与 `THIRD_PARTY_NOTICES.md`。

## 开源边界声明

本仓库为 **Agent 记忆集成框架的公开参考实现**，仅包含通用接口、适配器与示例代码。

- **不含**：底层财务/税务算子、题库、A 股加工数据、验证规则、客户数据与内部部署配置；
- 依赖的外部 LLM/知识库服务不随本仓库分发；示例数据均为合成数据；
- 本仓库不构成任何审计、法律、税务或其他专业意见；LLM 仅做抽取与组织，不做确定性计算；
- 学术引用请引用相关论文（见 CITATION）；商业授权/合作请联系作者。

历史与更完整的实现以作者私有主线为准；本仓库按框架原型定位维护。
