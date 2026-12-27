"""仅把已经人工审核的单个本地提交推送到固定远端的新分支。"""
import argparse
from pathlib import Path
import re
import subprocess
import sys
from . import ROOT

ALLOWED = re.compile(
    r"(?:\.gitignore|\.gitattributes|README\.md|LICENSE|CHANGELOG\.md|CONTRIBUTING\.md|index\.html|"
    r"\.nojekyll|(?:guide|coach)\.html|read/(?:[a-z-]+|CK12-[a-z-]+|SKILL)\.html|"
    r"requirements(?:-kb|-ocr|-reader|-windows)?\.txt|ck12/[a-z_]+\.py|tests/[a-z_]+\.py|config/example\.json|"
    r"assets/(?:(?:style|reader|coach|ai)\.css|(?:content|app|coach|ai|drill|papers|library)\.js|(?:desk|mobile|planner|library)\.png)|"
    r"assets/math/(?:LICENSE|katex\.min\.js)|skills/ck12/assets/(?:lab\.html|linear\.xlsx|linear\.pptx)|"
    r"assets/ocr/(?:LICENSE(?:\.md)?|NOTICE\.txt|(?:chi_sim|eng)\.traineddata\.gz|tesseract-core-lstm\.wasm\.js|(?:worker|tesseract)\.min\.js(?:\.LICENSE\.txt)?)|"
    r"agent/(?:CK12\.md|index\.html|copy\.js)|"
    r"data/(?:subjects|bank|books|graph|modes|sources|textbooks|standards|exams|editions|papers|courses|packs|review|dialogue-eval)\.json|docs/[a-z-]+\.md|"
    r"skills/ck12/(?:SKILL\.md|agents/openai\.yaml|references/(?:graph\.json|index\.md|learning\.md|gaokao\.md|media\.md|dialogue\.md|CK12-[a-z-]+\.md)))")
PUBLIC = "https://github.com/feeuoo/CK12-skills.git"


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT,text=True,encoding="utf8").strip()


def main():
    p=argparse.ArgumentParser(description="检查待同步版本，默认仅预览")
    p.add_argument("--publish-reviewed",metavar="完整提交号")
    args=p.parse_args()
    head=git("rev-parse","HEAD")
    if git("status","--porcelain"):
        raise SystemExit("请先检查工作区。此工具不会自动暂存或提交。")
    if (git("remote","get-url","--push","--all","origin").splitlines()!=[PUBLIC]
            or git("remote","get-url","--all","origin").splitlines()!=[PUBLIC]):
        raise SystemExit("目标仓库与 CK12-skills 不一致")
    base=git("rev-parse","refs/remotes/origin/main")
    if git("rev-list","--parents","-n","1",head).split()!=[head,base]:
        raise SystemExit("只同步基于已获取 origin/main 的单次普通提交")
    changed=git("diff","--name-only","--no-renames",base,head).splitlines()
    if not changed or not all(ALLOWED.fullmatch(name) for name in changed):
        raise SystemExit("变更为空或有清单外文件，需手动审核")
    for name in changed:
        item=ROOT/name
        if item.is_symlink() or (item.exists() and not item.is_file()):
            raise SystemExit("不支持链接和特殊文件")
    branch="review/ck12-"+head[:12]
    print(head,branch,*changed,sep="\n")
    if not args.publish_reviewed:
        print("尚未上传。检查 git show HEAD 中每个变更和图片，确认不含个人信息、密钥或未经授权的内容。")
        return
    if args.publish_reviewed!=head:
        raise SystemExit("审核提交号与本地版本不一致")
    subprocess.run([sys.executable,"-m","unittest","discover","-s","tests"],check=True,cwd=ROOT)
    remote = git("ls-remote","--heads",PUBLIC,"refs/heads/main").split()
    if not remote or remote[0]!=base:
        raise SystemExit("主分支已变更，先获取并复核")
    if git("ls-remote","--heads",PUBLIC,"refs/heads/"+branch):
        raise SystemExit("审核分支已存在，不重复推送")
    subprocess.run(["git","push",PUBLIC,head+":refs/heads/"+branch],check=True,cwd=ROOT)


if __name__=="__main__":
    main()
