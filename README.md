# AI 参数化珠宝设计 · v0.0.1

从裸石测量到可追溯的设计、工程候选和产品展示。首款为原创椭圆四爪座。系统独立运行，媒体平台可在未来消费已审核的展示产物。

**当前可运行范围**为合成 JSON 校验、变更依赖标识、不可覆盖的本地回执和模拟审核门禁。未连接 AI、CAD、预览器、渲染器或生产设备。所有样例均不可制造。

## 离线试跑

仓库根目录，Python 3.10+ 标准库，无需安装依赖、模型或密钥。

```sh
python3 contract.py examples/oval.json --out out
python3 -m unittest discover -s tests -v
```

首次显示 created，再跑同一命令显示 reused。修改 color 后 revision 改变，geometry 保持不变。输入无效返回非零。只在受信任的本地目录执行。

## 交接入口

- [设计到交付](docs/workflow.md) · [参数与模板](docs/parameters.md)
- [架构和模块接口](docs/architecture.md) · [阶段计划](docs/roadmap.md)
- [验收与故障处理](docs/acceptance.md) · [数据边界](docs/privacy.md) · [参考依据](docs/references.md)

下一步以独立的私有测量记录验证单款实体重建。许可证待定，公开可见不代表授予开源许可。
