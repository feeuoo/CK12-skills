# 在学习桌练一道题

从[真题练习](../index.html#drill)开始，先选中考重编题，直接试一题。选错后先写自己卡在哪里，再展开解析，找出最早和自己不同的那一步。选错因后会给一条针对性的检查办法。只做错一次时先标待核对。把值得重做的题加入错题本，点「同知识点再练」换题，隔日从错题本遮住答案复测。切换题目会清空本次草稿。

## 三类材料怎样区分

|入口|当前范围|使用方式|
|---|---|---|
|中考重编|福建 2022–2026、江西 2025 数学共 40 道|按[原卷](exams.md)题意重新设问，自编推导。部分题仅练其中一步。提交后可核对原卷题号及 PDF 文件页，注意混排。|
|高考真题整理|数学 2017–2026 共 584 条，语文、英语、物理、化学、生物、历史、地理、政治在 2017–2024 范围内合计 1,159 条|按需读取外部题包，保留整理者参考解。一个条目可能包含多问，整理序号并非卷面题号。|
|分科专项|三学段共 12,706 条，16 个分科题包|按年级及标签练习。没有真题年份，不能用来估计考频。|

以上数字是通过程序筛选的条目数。数学选择题排除识别到图依赖、选项或答案结构不完整的条目。其他科目要求有题面、答案和解析，剔除部分缺图、缺表及重复项。仍可能有题面缺失、答案错误、整理者生成的解析或公式未正确显示。实质性争议请回查[十年试卷入口](papers.md)，优先以考试机构发布的材料为准。未按全国各地逐卷逐题收全。

## 为什么这道题标为进阶

- 知识点使用来源标签、人工标注或按题面关键词匹配的首个标签。一题可能涉及多个知识点。综合与待分题不算考频。
- 专项题有星级时，1–2 星映射为基础，3 星为进阶，更高为挑战。中考重编按本次设问标注。其他缺星级条目按题面和解析长度作粗估。篇幅长可能仅因阅读材料长，请结合自己的实际表现选题。
- 考频按同一来源类别和学科、同一标签的出现年数，除以该类别同科已收录样本的年份数。一年多卷只算一个年份。分子分母不随界面上的地区、年份或难度筛选而变。例如科学记数法在五个中考样本年里有四年入选，无法据此推算下次考试的概率。
- 可自动比对的有明确选项、部分单一数值及完全相同的文本。等价表达、证明、作文等请对照解析自行评估。对选项有分歧可查原卷。未核对的模型推断不能当作得分。

## 如何带上 AI

只写自己试过的那一步，打开「请 AI 帮我看这一步」。外部题包默认只预填知识点和尝试，请用自己的话补充必要条件。核对后逐轮允许发送。需要图先试[图文实验室](../skills/ck12/assets/lab.html)，想让模型换题可选[生成互动自测网页](api.md)。本机小模型只选择课程问题。使用已安装的技能时，可要求有文件能力的 AI 参考[课件与表格](../skills/ck12/references/media.md)制作同主题作品。

## 按需读取与离线缓存

公开项目包含[题包清单](../data/packs.json)、[中考重编](../data/review.json)及程序，不包含外站整包题文、答案文件或教材扫描件。只在有权使用时点击读取。浏览器向固定版本的 GitHub 原始文件地址发起请求，不附个人 API 凭证。访问受限时可在本机打开相同版本的单个源文件。按 LF 行尾归一化后比对 SHA-256，版本不符不读取。离线校验需要现代浏览器，推荐使用本机服务。

如已合法取得下列两个版本的 Git 工作树，可分别命名为 banks 和 math，放在同一目录。使用命令前将示例路径替换为个人目录。请勿把缓存加入公开仓库。

```console
python -m ck12.packs --checkouts /path/to/checkouts --root /path/to/library
python -m ck12.desk --root /path/to/library
```

- [错题本题库](https://github.com/margrop/wrong-notebook-question-bank/tree/950201928c8048a12de3791826b367c74b9cdea8)提供分学科结构。专项来源含 [cn-math-taxonomy](https://github.com/xiaoyang111222/cn-math-taxonomy)，相关数据遵守 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)。高考来源见 [gaokao](https://github.com/rainewhk/gaokao) 及其所列 GAOKAO-Bench。程序许可与试题权利分开。
- [数学试卷整理](https://github.com/DxAThing/Gaokao-Math-Problems-Compilation/tree/27ebe86b2b65b9106f37772af2878e6e0d7ff0ed)和[上游整理](https://github.com/deekur/gaokaomath)分别见 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 与 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。新增筛选、难度与标签，涉及整理者授权的改编部分沿用相应许可。原卷、图文和第三方材料的权利仍归相关权利人。
- 公式由 [KaTeX](https://katex.org/) 在浏览器本地呈现，MIT 许可随程序置于 assets/math/LICENSE。

## 辅导策略从哪里来

参考 [Anthropic K–12 教学技能](https://github.com/anthropics/k12-teacher-skills)的学科任务拆分，改为学生先表达、逐轮判断需要短答还是提示。结合 EEF 关于[包容性教学](https://educationendowmentfoundation.org.uk/education-evidence/inclusive-teaching/schools/universal-approaches)、[错误解释](https://educationendowmentfoundation.org.uk/news/eef-blog-mistakes-and-explanations)及[利用例题促进数学表达](https://educationendowmentfoundation.org.uk/news/eef-blog-using-worked-examples-to-promote-high-quality-mathematical-talk)的讨论，设计更正误读、学生自述和逐步撤去提示的[对话示例](../skills/ck12/references/dialogue.md)。功能测试能检查交互和文件，不能证明实际学习成绩提高。
