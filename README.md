# AI 参数化珠宝设计 · v0.0.2

先让同一个耳钉方案可以反复修改，再接入 CAD 和渲染。修改主石、夹层、配石或镜头后，系统列出要重算的部件、要更新的画面和待复审项。所有输入均为合成数据。

## 先看改款效果

在仓库根目录使用 Python 3.10+ 标准库执行以下命令。无需联网或配置密钥。

```sh
python3 studio.py > study.html
```

用浏览器打开 `study.html`，切换七组预设。每次都从同一基线比较正面、侧面、部件和四个镜头。示意图只帮助理解变更范围，比例和配石数量不能用于下单。机位变更只在镜头清单中体现。

|试改|预计变化|保留|
|---|---|---|
|长方主石换成方形或圆形|镶口、底托、爪位、配石与装配复检|原材质|
|改夹层与侧面倾斜|底托、爪位、配石、耳针组件与装配复检|主石与镶口基准|
|换配石排布|配石、装配及其下游|主石和原有底托|
|只换配石色|配石材质与三个着色镜头|线稿及几何检查|
|单件改为成对展示|收尾镜头|单件几何和材料清单基线|
|改微距机位|微距镜头和整版复审|设计版本|

## 从命令行复现

```sh
python3 contract.py examples/oval.json --out out
python3 workflow.py examples/stud.json examples/board.json --compare examples/oval.json
python3 -m unittest discover -s tests -v
```

第一条生成不可覆盖的回执，再次运行显示 `reused`。第二条将两个设计放在同一分镜下比较，查看末尾的 `changes`。只改镜头时用 `--previous-board` 指定旧分镜。测试覆盖非法输入、回滚、失效范围、审核与缺帧补算计划。

**实现范围**为离线参数契约、依赖计划、合成示意和模拟审核。没有调用模型、生成 CAD 实体、输出 STEP/STL、执行真实碰撞检测、渲染影片或放行制造。展示和工艺候选共享装配来源，工艺路径始终锁定。

## 工程交接

- [三条视频的关键时点和设计取舍](docs/references.md) · [改款与分镜](docs/studio.md)
- [参数及版本](docs/parameters.md) · [工作流程](docs/workflow.md) · [模块架构](docs/architecture.md)
- [验收与故障处理](docs/acceptance.md) · [阶段计划](docs/roadmap.md) · [隐私边界](docs/privacy.md)

许可证待定。公开可见不代表授予开源许可。
