# CK12-skills　先让我试一步

**有问题就直接问。** 在已安装 CK12 的 Codex 里，说出你不懂的地方。Kimi Code CLI 装好后可用 `/skill:ck12` 加上问题。普通 Kimi 聊天或其他对话工具里也可以先问一句，想按 CK12 的方式继续时再发[单文件对话指南](agent/CK12.md)。

**[一分钟学会怎么问](docs/conversation.md)**　·　[Codex 与 Kimi Code CLI 技能文件夹](skills/ck12)　·　[复制 CK12 对话指南](https://feeuoo.github.io/CK12-skills/agent/)

**小学打基础，初中查漏补缺，高中面向高考练独立推理和迁移。** [进入高中九科专项](https://feeuoo.github.io/CK12-skills/#exam)，按自己的实际选科练习。

![状态](https://img.shields.io/badge/状态-试用版_0.3.1-14604C)
![课程](https://img.shields.io/badge/课程-中国国家课程导航-175456)
![部署](https://img.shields.io/badge/部署-离线练习与在线对话-B35527)
[![许可](https://img.shields.io/badge/许可-查看权利说明-6D644C)](LICENSE)

**[下载完整学习包](https://github.com/feeuoo/CK12-skills/archive/refs/heads/main.zip)**　·　[家长设置](docs/deploy.md)　·　[技能入口](skills/ck12/SKILL.md)　·　[查书与真题](docs/resources.md)　·　[10 组示范对话](docs/dialogues.md)

> **学生**　我写了 3x−4＝11，下一行是 3x＝7。哪里出了问题？<br>
> **CK12**　你想让左边只剩 3x。要抵消 −4，等号两边应该同时做什么？<br>
> **学生**　我刚才只想着移项，忘了两边要一起变。我再算一遍。

**需要练习或查资料时再打开网页。** [在线学习桌](https://feeuoo.github.io/CK12-skills/?lang=zh)　·　[直接刷题](https://feeuoo.github.io/CK12-skills/index.html#drill)　·　[拍题辅导](https://feeuoo.github.io/CK12-skills/coach.html)　·　[个人 API 设置](https://feeuoo.github.io/CK12-skills/read/api.html)　·　[查教材、真题与课程](https://feeuoo.github.io/CK12-skills/index.html#library)　·　[在线指南](https://feeuoo.github.io/CK12-skills/guide.html)

![CK12 学习桌实机截图，学生选择学段、知识点和提示方式](assets/desk.png)

**学生**决定从哪里开始、需要多少提示、什么时候独立再试。**家长**可以陪孩子选材料、看懂错因、约定下一步。**教师**可以导出课时任务单、分层练习和单独的教师卷。

**目录**　[学习流程](#学习流程) · [刷题与辅导](#刷题与辅导) · [技能清单](#技能清单) · [快速开始](#快速开始) · [资料与学友](#资料与学友) · [反馈与更新](#反馈与更新) · [常见问题](#常见问题) · [验收与风险](#验收与风险)

## 学习流程

```mermaid
flowchart LR
  A[学生选目标] --> B[自己先试]
  B --> C{能解释吗}
  C -->|卡住| D[AI 只提示一步]
  D --> E[验证先修或订正]
  E --> B
  C -->|能| F[换情境独立练]
  F --> G[说出下次怎样检查]
  G --> H[安排复测或暂停]
  I[教材页码与真题来源] -.核对题面.-> B
  J[家长和教师] -.按需复核.-> E
```

项目重点参考 [Anthropic 的教师技能及评测框架](https://github.com/anthropics/k12-teacher-skills)。在这里，备课变成学生选目标，课前推演变成学生先试，分层由近期表现决定，理解检查一次只追问一个判断。详见[四项改写与工具映射](docs/design.md)。

## 刷题与辅导

1. 打开[真题练习](https://feeuoo.github.io/CK12-skills/index.html#drill)，按学科、年份、知识点或估计难度选题。先写自己的答案或第一步。卡住时点「先给个提示」。
2. 想换一种讲法时，点「请 AI 帮我看这一步」。先核对待发送内容，用自己的话补充题意。可以直接问“为什么分母变大，一份反而更小？”也可以要求“只指出我第一次出错的位置”。AI 不会自动收到整份题包或答案。
3. 提交后展开解析，比较第一处不同，选出错因并加入[错题本](https://feeuoo.github.io/CK12-skills/index.html#log)。遮住答案重做，再用「同知识点再练」试另一题。

|练习来源|收录情况|怎样打开|
|---|---|---|
|中考数学题意重编|福建 2022–2026、江西 2025 公开卷改编 40 题，附原创提示和解析|随学习包提供，可离线作答，按卷页与题号查原题|
|高考真题整理|数学 2017–2026 年 584 项，其他八科 2017–2024 年 1,159 项|核对来源和权限后点「读取该题包」，或打开同版本本地文件|
|分科专项练习|12,706 项练习，单独列出|同样按需读取第三方题包，或匹配本地文件|

高考与分科统计只计算可检索的题目索引。第三方整理可能有缺图、转写和答案错误，先核对原卷。**样本考频**表示可用样本中出现该知识点的年份数，难度为估计值，两者都不能预测下一场考试。详见[题源、难度与考频说明](docs/drill.md)。

**讲解听不懂时，换一种方法试。** 例如先猜怎样让直线向下平移 2 个单位，再打开[一次函数实验](https://feeuoo.github.io/CK12-skills/skills/ck12/assets/lab.html#line)调一个参数。还可以试[分数](https://feeuoo.github.io/CK12-skills/skills/ck12/assets/lab.html#fraction)、[英语衔接](https://feeuoo.github.io/CK12-skills/skills/ck12/assets/lab.html#english)或[阅读证据](https://feeuoo.github.io/CK12-skills/skills/ck12/assets/lab.html#evidence)。

[下载公式探究表](https://feeuoo.github.io/CK12-skills/skills/ck12/assets/linear.xlsx)　·　[下载可编辑课件](https://feeuoo.github.io/CK12-skills/skills/ck12/assets/linear.pptx)　·　[AI 怎样判断学生卡在哪里](skills/ck12/references/dialogue.md)　·　[怎样选择图文、表格和课件](skills/ck12/references/media.md)

## 技能清单

一个可安装入口 `ck12`，显示名 **CK12**。学科卡和任务卡可以组合。如 `CK12-math-vision` 核对数学题面，`CK12-ch-errorbook` 整理语文错因，`CK12-math-plan` 安排数学短练。带学科代号的专项卡可直接使用。所有卡片共用[主指令](skills/ck12/SKILL.md)。

### 学科与课程活动

|教学组|模块|学习任务举例|
|---|---|---|
|语文|[CK12-ch 语文](skills/ck12/references/CK12-ch.md)|圈出能支持判断的词，再修改自己的句子|
|数学|[CK12-math 数学](skills/ck12/references/CK12-math.md)|说清数量关系、每一步的依据和检验方法|
|外语|[CK12-eng 英语](skills/ck12/references/CK12-eng.md)|预测语境、读写、限时自测和隔天再表达|
|科学|[CK12-sci 科学](skills/ck12/references/CK12-sci.md)、[CK12-phy 物理](skills/ck12/references/CK12-phy.md)、[CK12-chem 化学](skills/ck12/references/CK12-chem.md)、[CK12-bio 生物学](skills/ck12/references/CK12-bio.md)|从观察到证据，区分现象和解释|
|人文社会|[CK12-pol 道德与法治／思想政治](skills/ck12/references/CK12-pol.md)、[CK12-his 历史](skills/ck12/references/CK12-his.md)、[CK12-geo 地理](skills/ck12/references/CK12-geo.md)|比较史料、读图、用证据分析生活问题|
|技术与实践|[CK12-it 信息科技／信息技术](skills/ck12/references/CK12-it.md)、[CK12-tech 技术与工程](skills/ck12/references/CK12-tech.md)、[CK12-labor 劳动](skills/ck12/references/CK12-labor.md)、[CK12-inquiry 综合实践活动](skills/ck12/references/CK12-inquiry.md)|列约束、做任务、检验方案|
|体育与艺术|[CK12-pe 体育与健康](skills/ck12/references/CK12-pe.md)、[CK12-art 艺术](skills/ck12/references/CK12-art.md)|观察示范、说出标准、欣赏和表达|

[课程地图](docs/curriculum.md)给出 40 个有效学段与学科组合及版本依据。以学校课表为准。课程活动单独标示，不加入非主要选修课。当前专门外语卡限英语。

### 任务卡

|模块|何时调用|能得到什么|
|---|---|---|
| [CK12-study](skills/ck12/references/CK12-study.md) | 预习与自主学习 | 一张目标卡、一次尝试、一个待验证问题 |
| [CK12-tutor](skills/ck12/references/CK12-tutor.md) | 讲解与授课 | 短解释、一组正反例和学生复述 |
| [CK12-hw](skills/ck12/references/CK12-hw.md) | 作业引导 | 已确认步骤、一个下一步动作 |
| [CK12-vision](skills/ck12/references/CK12-vision.md) | 拍照识题 | 分区转写、待确认符号、确认后的任务 |
| [CK12-diagnosis](skills/ck12/references/CK12-diagnosis.md) | 掌握诊断与理解检查 | 证据数量、独立正确率、暂定层级、待验证先修与下一题 |
| [CK12-review](skills/ck12/references/CK12-review.md) | 知识复盘 | 回忆笔记、证据修正、复测点 |
| [CK12-grade](skills/ck12/references/CK12-grade.md) | 自评与辅助阅卷 | 逐题分、证据、扣分、争议项与复核入口 |
| [CK12-errorbook](skills/ck12/references/CK12-errorbook.md) | 错因诊断与错题本 | 条目、错误类型、核实的正解与解析、复测日期 |
| [CK12-transfer](skills/ck12/references/CK12-transfer.md) | 举一反三 | 同结构、换情境、辨边界三步训练 |
| [CK12-practice](skills/ck12/references/CK12-practice.md) | 分层练习与组卷 | 待确认方案、学生卷和独立教师卷 |
| [CK12-kb](skills/ck12/references/CK12-kb.md) | 教材证据问答 | 页码短引、解释、待核项 |
| [CK12-plan](skills/ck12/references/CK12-plan.md) | 日周月学习计划 | 月目标、周安排、今日首步和复盘时间 |
| [CK12-discipline](skills/ck12/references/CK12-discipline.md) | 自律与习惯打卡 | 两分钟起步、打卡、明日调整 |
| [CK12-mind](skills/ck12/references/CK12-mind.md) | 学习压力与心理支持 | 一句接纳、可拒绝的缓和动作、可行小步 |
| [CK12-interest](skills/ck12/references/CK12-interest.md) | 兴趣与抗挫折 | 可选小挑战、看得见的作品和复盘 |
| [CK12-peer](skills/ck12/references/CK12-peer.md) | 学友方法试用 | 方法卡、对照尝试、保留或放弃理由 |
| [CK12-lesson](skills/ck12/references/CK12-lesson.md) | 备课与任务单 | 课时方案、三级任务、出口题、观察记录 |
| [CK12-ch-write](skills/ck12/references/CK12-ch-write.md) | 中文作文辅导 | 选材问题、结构卡、一处自改 |
| [CK12-eng-write](skills/ck12/references/CK12-eng-write.md) | 英文写作辅导 | 任务核对、错误标注、自改句 |
| [CK12-math-step](skills/ck12/references/CK12-math-step.md) | 数学难题分步 | 条件表、下一小步与检验动作 |

[完整路由表](skills/ck12/references/index.md)　·　[知识点与先修关系](https://feeuoo.github.io/CK12-skills/read/graph.html)　·　[配置示例](config/example.json)

## 快速开始

**先在对话里试一次**　按[对话入门](docs/conversation.md)选用已安装的 CK12 或[单文件指南](agent/CK12.md)。可以直接问“这个符号是什么意思？”或“能换个例子讲吗？”用现有对话工具时，无需在学习桌另配 API。小学使用开放式生成须有家长或教师在场指导。

**想在网页里问 AI**　进入学习桌或拍题页，点「问 AI · 个人 API」，选择服务商和账户可用的模型，测试连接。核对将发送的文字，确认后追问。公网站点不预置密钥。长期凭证推荐使用[本机服务](https://feeuoo.github.io/CK12-skills/read/api.html)。

**只想现在练一题**　[下载](https://github.com/feeuoo/CK12-skills/archive/refs/heads/main.zip)后完整解压，双击 `index.html`。不需要账号、模型或 Python。先选学段、学科和目标，再尝试、看提示或换题。固定练习不调用外部服务。原站资料需要联网。

**想让网页帮忙整理问题**　展开「带一道自己的题来问 AI」，写下脱敏题目和尝试，选择任务，点「生成对话提示词」。核对后粘贴到获准使用的对话工具。支持技能的客户端也可安装整个 [skills/ck12](skills/ck12) 文件夹。

**电脑上已有 Python**　在仓库根目录运行下列命令。最后一条只显示组卷方案，确认后再追加 `--confirm`。

```console
python -m pip install -r requirements.txt
python -m ck12 prompt math.linear --mode diagnosis
python -m ck12.kb demo
python -m ck12.kb ask-kb 分数 --book-id ck12-demo
python -m ck12 paper eng.past --count 3
```

[在线、离线及本机模型安装步骤](docs/deploy.md)　·　[本地拍题](docs/vision.md)　·　[教材导入与页码复核](docs/kb.md)

|我想做什么|先做的动作|下一步|
|---|---|---|
|拍题、找错因、订正|核对模糊负号，自己写第一行|[数学示例和错题条目](docs/dialogues.md)，再做一道换情境题|
|练习英语、给自己判分|先找时间线索，独立完成后逐项找证据|[预习、测验和自评](docs/dialogues.md)，复核后换句再说|
|安排作业、打卡|输入可用时间与截止日|先做两分钟，受阻就减量或暂停|
|担心失败、没兴趣|先说希望休息还是换一种任务|[用一次小挑战试新方法](docs/peers.md)，不做心理诊断|

![时间安排和自愿打卡实机截图](assets/planner.png)

## 资料与学友

可立即试读 [两页原创分数讲义](examples/fractions.pdf)，或直接在线打开[数学课时任务单](https://feeuoo.github.io/CK12-skills/examples/CK12%20课时任务单%20·%20一元一次方程.html)。

在[学习桌资料库](https://feeuoo.github.io/CK12-skills/index.html#library)先查目录，打开原站时需要联网。

- [教材分册](docs/editions.md)覆盖 40 个学段与学科组合，含 2,354 条分册记录和 3 条学校用书目录。其中 170 条可按附件名找电子教材，1,270 条可定位到地区目录 PDF 的具体页。各地可能收录同一册，目录页码只用于查书名。
- [2017–2026 中高考真题与答案索引](docs/papers.md)列出 17,668 条链接，其中 377 条核过答案入口，65 条核过解析入口。部分目录页可能尚未发布试题，同一份卷子也可能在不同平台出现。
- [课程清单](docs/courses.md)提供 54 节国家平台课程、28 个 B 站视频和 18 门高校慕课。国家平台和慕课列出原站评分，B 站列出收藏与点赞。看课前先列一个问题，看完合上视频再独立试一次。

v0.2.0 的基础目录含 648 条资料记录。各批次存在重叠，不能相加推算实际册数、套卷数或题数。首批个人建库验证使用 58 份 PDF、4,984 页，其中 18 份为中考试卷。个人库仅公开题录、授权线索、文件指纹和定位信息。

[各学段各科收录范围](https://feeuoo.github.io/CK12-skills/read/coverage.html)　·　[按学科查原卷页码](https://feeuoo.github.io/CK12-skills/read/exams.html)　·　[选教材](https://feeuoo.github.io/CK12-skills/read/textbooks.html)　·　[订正与分散复测](https://feeuoo.github.io/CK12-skills/read/learning.html)

**尚未覆盖全部教材全文、小学历年卷和全国普通高考整卷。** 课标、教学指南、补充读物与教材分别统计。原站提供阅读不等于可以复制或再发布。

![检索五年级数学教材出版单位](assets/library.png)

[找一套历年卷](docs/resources.md)　·　[学友经验与同伴互教卡](docs/peers.md)　·　[导入自己的授权材料](docs/kb.md)

## 反馈与更新

复盘时学生自选“先画图”“慢一点”等偏好，可随时跳过。本地记录帮助下次选任务。维护者用重新编写的匿名题例改技能、跑测试、核对版本再提交。**学习档案、原始图片、个人错题和真实聊天不进入 GitHub。**

[贡献和人工／自动同步说明](CONTRIBUTING.md)　·　[版本记录](CHANGELOG.md)　·　[隐私与清除](docs/privacy.md)

## 常见问题

**所有题都可以自动判分吗？**　153 个原创诊断探针和 97 条先修关系用于定位问题。其中 13 个知识点另配 56 道原创练习，41 道填空有参考键值，15 道表达题附量表。其他题目先自评再请成人复核。AI 辅助意见需核实。

**能直接把学校试卷发给 AI 吗？**　先核对学校规定、平台权限与资料使用许可。遮挡个人信息，优先只描述卡住的一步。正式考试不提供作答帮助。

**需要把整套安装到每个平台吗？**　只用网页无需安装技能。普通对话可复制文字。浏览器拍题页自带中英文字库，首次识别需下载资源。本机 PDF 识别与离线推理服务需要另行准备。

## 验收与风险

- [验收题与上线检查表](docs/acceptance.md)覆盖离线工具、学生对话、隐私、心理支持和学段选择。不同模型、识别引擎和平台需分别验收。
- 课表和教材版次可能变化。图谱是代表性示例，未穷尽全部课标条款。打分和分层只用于练习。
- 学习压力支持不替代专业帮助。出现安全风险先停下学习，寻求可信成人和专业支持。详见[家庭使用边界](docs/privacy.md)。

感谢 [Anthropic 与 Learning Commons](https://github.com/anthropics/k12-teacher-skills) 及[参考项目作者](docs/design.md)。本项目独立编写，无官方背书。[权利与许可说明](LICENSE)适用于当前版本，第三方资料受各自授权约束。

如果它让你少看了一次答案、多做了一步推理，欢迎点 **Star** 或分享[家长、教师与学生传播素材](docs/share.md)。检索关键词包括中国课标、自主学习、AI 辅导、错题本、分层练习和教材检索。
