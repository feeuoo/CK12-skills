# 怎样改进 CK12

学生的原始作答和兴趣留在个人设备。公开改进只用重新编写的虚构例题。请勿在公开分支、Issue 或提交历史里附上学习记录、未获许可的课本、试卷、图片或真实求助内容。

## 从一次反馈到下一版

1. 学生可在每次任务结束时跳过反馈，或在复盘页更新表达、讲解、节奏、兴趣、拍题偏好与希望得到的支持。在同一设备保存须先获得适当同意。浏览器记录不会自动传给维护者。
2. 家长按周对照独立作答、提示后完成、错因与变式表现。用单独的匿名汇总判断是否值得改，如“练习中有两次把等号看作移项口令，改为先问左右两边做了什么”。不上传原始汇总或能识别个人的小样本。
3. 维护者新写一题重现问题，记录原行为和预期，修改对应源文件。通用规则改 skills/ck12/SKILL.md，学科改 data/subjects.json，任务改 data/modes.json，先修关系改 data/graph.json，题库改 data/bank.json。修改分层时同时更新主指令、assets/app.js、测试及说明。扫描件、提醒、身心支持或兴趣任务需要补一条边界测试。
4. 运行下列检查。程序生成 references 与 assets/content.js，请修改源数据后统一重建。对照 [人工验收](docs/acceptance.md)，将匿名结果写入 CHANGELOG.md。新增资源需提供原站 URL、年级、出版者、版本、访问条件、核验范围与可再分发依据，授权不明只记录索引。
5. 发布前由人逐项审阅全部内容，尤其图片、个人路径、题库来源和模型提示。记录提交号与回退版本。家庭用户只需解压新版本，保留旧版本直到完成检查。

## 手动同步

从全新克隆开始，在仓库根目录运行。首次按 [部署说明](docs/deploy.md) 装依赖。以下示例只更新通用任务及生成的卡片。

```console
git fetch origin
git switch -c improve/prompts origin/main
python -m ck12.build
python -m unittest discover -s tests -v
git status --short
git add data/modes.json skills/ck12/references assets/content.js CHANGELOG.md
git diff --cached --stat
git diff --cached
git commit -m "feat(study): 先问学生卡在等式哪一步"
git show HEAD
git push -u origin improve/prompts
```

编辑源文件应在建分支后、重建前完成。模板为 `类型(模块): 动作和目标`。在 [CK12-skills](https://github.com/feeuoo/CK12-skills) 发起合并请求，写清改动与测试结果。未获得项目写权限时可提交自己的分支或仅导出补丁。

## 授权后的自动推送

有权限的维护者可在本地审核完成后，用这两步替代上面的 push。只处理基于已获取 origin/main 的单个普通提交。脚本检查干净工作区、文件清单、远端、单元测试和提交号。它不能判断文件内容是否涉及隐私。

```console
python -m ck12.sync
python -m ck12.sync --publish-reviewed 已审阅的完整提交号
```

第二条中的提交号必须替换为第一条显示且已用 git show 核对的版本。推送至 review/ck12-提交号前12位，分支是公开的。远端已变、分支已存在或检查失败就停止。没有后台定时任务，不自动合并。如使用具备 GitHub API 权限的工具，按同一审核清单读取 main 当前版本、新建分支、仅写审定文件、读回提交号再发起人工评审。不给学生客户端分配仓库写入权限。

没有写权限时用 `git format-patch -1 HEAD -o ../ck12-patches`，只将已检查的补丁交给维护者。没有 Git 时复制逐项检查过的技能文件与 CHANGELOG 到新目录再压缩，由有权限的成人上传到新分支。不要打包整个用户目录。

## 回退

个人试用可切回上一次解压的目录。仓库共享历史用 `git revert 要撤销的提交号` 创建反向提交，运行测试后按同一流程送审。遇到冲突先停止并核对双方改动。若误传敏感数据，立即停止传播并联系维护者处理，单纯撤销提交不能清除历史副本。
