# 家长第一次设置 CK12

**直接使用**　打开[学习桌](../index.html) 或 [拍题辅导](../coach.html)，点击「问 AI · 个人 API」。见 [个人 API 设置](api.md)。主页和拍题页是独立会话，使用完毕请先导出需要的记录。公开站不保存个人配置。固定题可完全离线使用。

## 先盘点能用什么

先下载并完整解压 [仓库 ZIP](https://github.com/feeuoo/CK12-skills/archive/refs/heads/main.zip)。保留 index.html 旁的 assets 文件夹。只想做固定练习，双击 index.html 即可。需要 AI 再往下选。

|目标|本地不装模型|在线对话|家长或教师要做的准备|
|---|---|---|---|
|课程卡、自测、计划、复盘|浏览器读本地数据，能选题、部分核对、排 7 天、打卡、导出|粘贴提示词按轮完成，跨会话不保证记忆|核实年级、课表、学制和教材，约定是否保留记录|
|持续 AI 交互|另装本机推理服务和权重，否则用同伴问答|需有合规账号且允许使用，支持粘贴即可|确认服务的年龄和学校要求，小学由成人当面指导|
|读文件与图像|本地 PDF 库和可选 OCR。拍题页只处理你手动选择的图|需平台支持上传和视觉；否则手打|先遮挡个人信息并核查使用权，绝不提交密码、整本受限教材或其他学生作业|
|联网与知识库|浏览器可离线搜目录；原站访问需网络。自备 PDF 可断网检索|无联网或文件工具时用允许分享的短摘录|选正确版本，核对印刷页与 PDF 页|
|运行代码与导出|安装 Python 可导出 HTML、可选 Word|无法运行代码就输出 Markdown，复制进 Word 或 WPS|区分学生卷与成人卷，打印前复核|
|提醒、兴趣和情绪支持|计划页提供剩余作业、打卡选项；纸质日历也可用|不会默认调用日历、联系人或外部记忆|由学生选择陪伴方式；成人可手动设闹钟、一起复盘，严重情绪问题请及时求助|
|更新仓库|下载新版本到新目录，个人数据与代码分离|需维护者单独授权 Git 或 GitHub|普通家庭无需 GitHub 写权限。公开分支也不能存学生信息|

### 第一次练习

1. 打开「自主练习」，选「初中 → 数学 → 一元一次方程」。先在纸上写一步。想让系统核对就只输入最后的数字，想讨论过程就写自己的尝试，点击「生成对话提示词」。
2. 也可以展开「带一道自己的题来问 AI」。输入题面后停止用示例题判分。按「AI 任务」选作业、复盘、作文、计划或学习支持。请先检查提示词中将分享的题目、偏好与尝试。
3. 答错后可在原题重试，或选择错因收入错题本。订正后点「做一道变式」。无配套答案的课程节点提供自我解释和逐点自评，结果交成人复核。
4. 进入「计划与打卡」。填的是扣除课表、课外安排、休息后的可用分钟数。选月目标，填一项作业和近期考试，检查 7 天建议。未排完的任务需协商。每周重排一次，长期多科安排由 CK12-plan 汇总。
5. 在「错题与复盘」自愿选择讲解偏好。默认只在本次页面生效。若启用持久保存，浏览器重新打开同一路径后可能恢复记录，具体取决于浏览器。不要在共用电脑启用。

## 选一种 AI 入口

### 普通在线聊天

将学习页生成的文字粘到允许使用的对话框中，也可以把 [总指令](../skills/ck12/SKILL.md) 正文、[学科卡和任务卡](../skills/ck12/references/index.md) 依次放进项目指令。没有系统指令权限就将其合并为第一条消息。只补一个学生当前的问题，等 AI 提问再回应。下次只带走“我试到哪一步、哪种提示有用、下次测什么”。无法上传图片时按[拍题说明](vision.md)回填。

> 我在初中七年级，看到 3x−4＝11。我写成 3x＝7，不知道哪一步变了。先听我解释，每次只问一个问题。

### 支持技能的客户端

只需安装 **skills/ck12 整个目录**，保留 SKILL.md、agents 与 references。安装这一个入口就能按卡片名组合调用。完整程序与资源库另留在解压的仓库中。客户端只读到技能文件时，不能假定它可运行本地程序。

在项目根目录使用 PowerShell 为当前项目安装到 Codex 可发现的位置。发现同名文件先停止，按版本另建目录。

```powershell
if (Test-Path -LiteralPath '.agents/skills/ck12') { throw '已有同名技能，请核对版本' }
New-Item -ItemType Directory -Force -Path '.agents/skills'
Copy-Item -LiteralPath 'skills/ck12' -Destination '.agents/skills/ck12' -Recurse
```

重新载入项目后用 `$ck12 请用 CK12-math-diagnosis，先让我解释为什么移项。` 另一个项目需要单独安装。Claude Code 可按同样步骤替换为 `.claude/skills/ck12`，用 `/ck12`。其他工具如 WorkBuddy 若支持技能目录，导入同一文件夹；否则使用普通聊天路径。以客户端实测发现为准。参见 [Codex 技能说明](https://developers.openai.com/codex/skills/) 和 [Claude Code 技能说明](https://code.claude.com/docs/en/skills)。

### 家庭电脑、本地模型与断网电脑

命令均在仓库根目录运行。建议 Python 3.12，Windows 可把 python 换成 py。纯提示词与 HTML 输出只需标准库。需要 PDF 和 Word 时在独立虚拟环境安装依赖。

```console
python -m venv .venv
```

Windows PowerShell 运行 `.\.venv\Scripts\Activate.ps1`。macOS 或 Linux 运行 `source .venv/bin/activate`。不便激活时直接调用虚拟环境下的 Python。

```console
python -m pip install -r requirements.txt
python -m ck12 --config config/example.json
python -m ck12 prompt eng.past --mode eng-write
python -m ck12.kb discover 真题 江西 数学
python -m ck12.kb demo
python -m ck12.kb ask-kb 分数 --book-id ck12-demo
```

断网前在同系统、架构和 Python 版本的联网机运行 `python -m pip download -r requirements.txt -d ../wheels`，带走 wheels 后用 `python -m pip install --no-index --find-links ../wheels -r requirements.txt`。本地预设只允许 action、node、mode、count、docx，不能提前填写成人确认、授权或密钥。

已有 [Ollama 本机对话接口](https://docs.ollama.com/api/chat) 时，家长先确认模型许可、硬件和实际安装的模型标签，确保本地推理服务禁用云端或断开外网。此处的 chat 命令只把文字发给 127.0.0.1 的 11434 端口，不启动服务、不下载模型。将示例中的“本机模型名”替换后执行。

```console
python -m ck12 chat math.linear --mode diagnosis --model 本机模型名
```

输入一句尝试再等回应，输入 `/退出` 结束。小学需成人在场并加 `--adult`。命令行会话只在进程中带入最近若干轮，浏览器档案不会自动传给模型。若服务不可用，改用 prompt 命令，或让同伴照卡片追问。

## 成人辅助

先看[学校课程与七组教学模板](curriculum.md)。按“确认本课要独立做什么 → 看学生原有尝试 → 预测误区 → 安排关键任务 → 同目标分层 → 独立出口题 → 次日复测”组织。课时示例为 35 分钟，可按课表改。下列第一行生成教案，第二行仅预览组卷方案，第三行须在认可方案后运行。

```console
python -m ck12 lesson math.linear --docx
python -m ck12 paper eng.past --count 3 --adult
python -m ck12 paper eng.past --count 3 --adult --confirm --docx
```

输出默认在用户主目录下的 `.ck12/out/时间戳`。可用 `--out` 指定新目录。去掉 `--docx` 只生成 HTML。组卷去掉 `--adult` 只出学生卷。请单独发学生卷。成人标记只是操作人声明，离线软件本身不提供账号隔离。

- 153 个节点均支持课时任务单。自动组卷从 [原创题库](../data/bank.json) 按基础、中等、拔高轮取，`math.frac` 和 `math.linear` 各 9 题，`eng.past` 10 题，`ch.detail` 1 题。其他主题可让 AI 先出蓝图，再用 [CK12-practice](../skills/ck12/references/CK12-practice.md) 补编并人工审题。严禁把生成题标为真题。
- 英语先用 CK12-eng-study 对照课本标题预测语境，标出时间线索。小测前确认题量，完成后用 CK12-eng-grade 区分时间判断和动词形式。用 CK12-eng-errorbook 自己订正，再用 CK12-eng-transfer 换成疑问句或真实经历。隔天合书复述，第三、七天按结果调整。
- 主观题逐项自评，交给获准的 AI 时附上量表和已脱敏作答，请它逐点引用证据、列扣分、标争议，再由成人复核。离线页不会假装理解自由文本或自动判作文分。

[回到首页](../README.md)
