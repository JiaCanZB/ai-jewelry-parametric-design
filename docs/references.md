# 参考依据与限制

下列观察来自公开说明、可见画面和章节摘要。登录限制下未完整逐帧核验，未获得源码。仅提炼流程，不复制程序、造型、视频或音轨。

1. [钻石镶嵌与展示](https://www.douyin.com/video/7722039090299915547) 提及 GPT Astra 和 Blender。作者自述节省时间，无独立对照。
2. [参数化调整](https://www.douyin.com/video/7722464057894145318) 作者提到 GPT、Skydive 和 Blender。00:15 参数化界面涉及换石、周边跟随、夹层和倾斜，02:11 分镜及碰撞反馈，03:15 材质和单帧审查后渲染，04:02 专业经验。由此拆分编辑、检查和渲染阶段。
3. [重复修改工具化](https://www.douyin.com/video/7723670793732754697) 启发模板复用与产品动画。喷蜡数据为作者陈述，未验证生产结果。

## 后续实现查阅

[CadQuery 入门](https://cadquery.readthedocs.io/en/stable/intro.html) 与 [交换格式](https://cadquery.readthedocs.io/en/stable/importexport.html) 用于实体和导出路线评估。[Three.js GLTFLoader](https://threejs.org/docs/pages/GLTFLoader.html) 用于浏览层。[Blender 手册](https://docs.blender.org/manual/en/latest/) 用于镜头与渲染规划。[Skydive](https://openai.com/zh-Hans-CN/index/meet-skydive/) 仅作可选交互入口，几何由独立内核执行。尚未进行这些组件的集成测试。
