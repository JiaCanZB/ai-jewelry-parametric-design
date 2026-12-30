# 贡献约束

先读 docs/privacy.md 和 docs/acceptance.md。公开测试仅用原创合成输入。禁止提交真实资产、内部代码、凭证和运行目录。
修改字段须同步 contract.py、examples、参数说明和负例，变更散列语义须升级契约版本。禁止让模型执行脚本、越权重试或自行签发审核。
在空目录解包候选，执行 README 两条命令并重跑 CLI。检查 git diff --cached、git ls-files 与 git log -p，记录结果和未验证项。不得把模拟检查写作工艺结论。
