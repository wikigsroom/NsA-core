# v0.9.1 · 独立签名权限修正 / Isolated signer read-policy fix

2026-12-03（Asia/Taipei）。本次是服务器与部署模板修正；Android 保持 0.6.0/code 6，Room 4、投影 4、HTTP 扩展 1.5.0、内容/存档 schema 1 和 ABI 1 不变。使用流程、35 项补全和候选身份见 [v0.9.0 手册](operations-v0.9.0-2026-12-02.md)与[原始执行记录](verification/completion-v0.9.0-2026-12-02.json)。本次没有实际部署或操作手机。

升级 v0.9.0 时，审批绑定新增游戏的限制声明，需要独立 signer 读取 `game` 记录。旧 PostgreSQL RLS 模板没有允许该类记录，因此在真正受限的数据库角色下无法签发；SQLite 主机测试未执行 PostgreSQL 权限。本次补齐只读允许清单，并在声明记录不可见或不存在时明确拒绝，避免以缺失记录继续审批。`limitations_declared` 只有布尔值 `true` 才是明确声明；缺失、false、整数或字符串均不能获得肯定审批。

The v0.9.0 approval binding added the game's limitations declaration. The isolated signer therefore needs `game` metadata, which the former PostgreSQL RLS read allowlist omitted. A restricted production role could not issue the release. SQLite host tests do not exercise PostgreSQL role enforcement. This patch adds only that read kind and denies explicitly when the declaration record is unavailable. Only boolean `true` is an affirmative declaration; missing/false/numeric/string legacy values fail closed.

升级时由数据库维护人员先审查现有策略，再对已有策略应用[增量脚本](https://github.com/wikigsroom/NsA-core/blob/v0.9.1/services/signing/migrations/0001-game-declaration-read.sql)。全新环境使用[完整权限示例](https://github.com/wikigsroom/NsA-core/blob/v0.9.1/services/signing/postgresql-boundary.sql)，并自行审核角色、schema 和迁移。两个文件均是受控部署输入，不会由启动自动执行。该改动不开放反馈、诊断、身份或任意工件读取，也不增加 signer 的业务写权限；签名私钥仍只在独立签名环境。桌面配套工具压缩包提供文档；服务源码与策略脚本从对应 Git 标签获取。

For an existing deployment, the DBA reviews and applies the additive policy script. A fresh deployment uses the complete reviewed boundary example. Neither script is executed automatically at service startup. No feedback, diagnostic, identity or arbitrary artifact reads are added, and business writes remain forbidden. The private signing key stays in its isolated environment. Align API/worker/signer versions and verify permitted signing plus unavailable-declaration rejection under the real provisioned role before production acceptance.

现有策略增量的完整内容如下，便于离线审阅；本轮未执行。The complete existing-policy migration is reproduced for offline review; it was not executed in this turn.

```sql
BEGIN;
ALTER POLICY nsa_signer_read ON public.records TO nsa_signer
  USING (kind IN ('schema','game','release','rights','manifest','evidence','app_update','app_update_candidate','revoked_key','policy_sequence','policy_snapshot'));
COMMIT;
```

回归直接使用真实 SQL 中的允许记录类型，运行同一个签发审批解析器，并检查有/无 `game` 可见性和旧声明类型；这是主机契约检查，不能冒充 PostgreSQL 实际角色验收。实际结果见[修正版验证记录](verification/completion-v0.9.1-2026-12-03.json)。真机、G0、性能、实际部署及新截图继续按用户安排暂缓，既有验收账本保持不变。已有两份私有 APK 的 Android 程序没有因为服务器权限修正而改变，仍明确记录编译提交 `89ea2af`；不将它们重新标注为新标签编译。


[Published release / 正式发行](https://github.com/wikigsroom/NsA-core/releases/tag/v0.9.1) · [Public read-back / 公开回验](verification/release-v0.9.1.json). 发布和电脑回验均已完成；实际数据库角色与真机/部署继续按安排暂缓。
