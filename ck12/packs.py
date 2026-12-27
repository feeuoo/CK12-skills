"""Prepare a private study cache from fixed public releases. Never publish the question text."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from . import ROOT, dataset

BANK = "margrop/wrong-notebook-question-bank"
BREV = "950201928c8048a12de3791826b367c74b9cdea8"
MATH = "DxAThing/Gaokao-Math-Problems-Compilation"
MREV = "27ebe86b2b65b9106f37772af2878e6e0d7ff0ed"
SUBJECT = dict(math="math", english="eng", chinese="ch", biology="bio", chemistry="chem",
               physics="phy", history="his", geography="geo", politics="pol", science="sci")
STAGE = {"primary":"小学", "junior_high":"初中", "senior_high":"普高"}
# The first matching topic is a navigation hint, not an official exam label.
RULES = {
 "math":"集合:集合|交集|并集|cap\\b|cup\\b;复数:复数|共轭|虚部|虚数|\\\\i\\b;向量:向量|\\\\vec|\\\\bs\\b;概率:概率|随机变量|分布列|随机事件;统计:中位数|方差|样本|统计|平均数|回归;计数:排列|组合|二项式;数列:数列|等差|等比|前.+项和;立体几何:棱|空间|锥|圆柱|球的|平面与平面|体积;圆锥曲线:椭圆|双曲|抛物线|离心率|焦点;三角与解三角形:三角形|sin|cos|tan|弧度|三角函数;导数:切线|导数|极值|导函数;平面几何:直线|圆的|圆心|圆与|坐标系;函数:函数|单调|对数|指数|定义域|log|ln\\b;不等式:不等式|取值范围|恒成立;逻辑:命题|充分|必要",
 "ch":"文言文:文言|加点的词|史记|列传;古诗文:诗歌|古诗|诗句|词作|这首|名篇;语言运用:语病|成语|语段|衔接|句子|词语;写作:作文|写一篇|不少于.+字;现代文阅读:材料|小说|文本|文章|作品|阅读",
 "eng":"短文改错:改错|修改|错误;完形填空:完形|空白处的最佳;语法填空:适当形式|语法|适当的单词;写作:写一|假定你|写信|书面;阅读理解:阅读|according to|passage|author|text",
 "phy":"动量:碰撞|动量|冲量;电磁感应:磁通|感应电动势|线圈;电场与磁场:磁场|电场|点电荷|带电;电路:电流|电阻|电路|电压;热学:温度|热力|气体;波和光:波长|光线|折射|光电|振动;原子物理:核反应|原子核|衰变;能量:动能|势能|机械能|功率;运动与力:速度|加速|小球|物块|摩擦|轨道|受力",
 "chem":"化学平衡:平衡|速率|常数;有机物:有机|分子式|同分异构|烃;电化学:电极|电池|电解;物质结构:周期|原子|元素|化学键;溶液与离子:溶液|离子|溶解度;氧化还原:氧化|还原|化合价;物质的量:摩尔|物质的量|阿伏加德罗",
 "bio":"遗传与变异:基因|遗传|染色体|性状|DNA;生态:生态|种群|群落|食物链;调节:激素|神经|免疫|稳态;能量代谢:光合|呼吸|能量|ATP;细胞结构:细胞|细胞膜|线粒体",
 "his":"世界近现代史:英国|美国|欧洲|苏联|法国|德国|工业革命;世界古代史:罗马|雅典|希腊;中国近现代史:革命|民国|新中国|共产党|清末|改革开放|近代;中国古代史:周代|秦|汉|唐|宋|元朝|明代|明朝|清代|清朝|战国|春秋",
 "geo":"农业区位:农业|种植|耕地|灌溉;产业与交通:运输|港口|工业|企业|产业|铁路;人口与城市:人口|城市|城镇;自然地理:降水|气温|河流|地形|气候|风向|海拔|土壤;区域发展:地区|区域|发展",
 "pol":"经济:价格|消费|市场|经济|就业|企业;文化:文化|精神文明|传统|艺术;哲学:哲学|唯物|辩证|矛盾|认识论;法治:宪法|法律|法治|民法;政治生活:政府|政协|人大|人民|民主|国际"
}


def topic(code,text):
    for item in RULES[code].split(";"):
        key,expr=item.split(":",1)
        if re.search(expr,text,re.I):
            return key
    return "综合与待分题"


def level(stem, answer, explanation, stars=None):
    if stars:
        return 0 if stars<=2 else 1 if stars==3 else 2
    units=len(re.sub(r"\\[a-zA-Z]+|\s","",explanation))
    if units>420 or (len(stem)>600 and not re.fullmatch("[A-D]",answer)):
        return 2
    if units<120 and len(stem)<300:
        return 0
    return 1


def normalize(data):
    return data.replace(b"\r\n",b"\n")


def verified(path, pack):
    if path.is_symlink() or path.stat().st_size>6000000:
        raise ValueError("请核对题包")
    raw=normalize(path.read_bytes())
    if sha256(raw).hexdigest()!=pack["sha"]:
        raise ValueError("题包版本不匹配")
    return raw


def candidates(code, raw, kind):
    text=raw.decode("utf-8-sig")
    seen=set()
    if kind=="卷":
        parts=text.split(r"\begin{problem}")[1:]
        for i,part in enumerate(parts):
            q=part.split(r"\end{problem}",1)[0]
            a=re.search(r"\\begin{answer}\s*([ABCD]{1,4})\s*\\end{answer}",part)
            sol=re.search(r"\\begin{solution}([\s\S]+?)\\end{solution}",part)
            if not a or not sol or r"\choices" not in q:
                continue
            if re.search(r"如图|图中|框图|示意图|直观图|下图|图所示|\\(?:begin|include|input|Figure|problem|fig|tikz|draw)|img/|\\end\{tabular",q+sol[1],re.I):
                continue
            if len(q.split(r"\choices"))!=2 or len(re.findall(r"(?m)^\s*\{.*\}\s*$",q.split(r"\choices")[1]))!=4:
                continue
            label=topic("math",q)
            yield [i,label,level(q,a[1],sol[1]),0,12]
        return
    for i,q in enumerate(json.loads(text)["questions"]):
        question=q["text"].strip()
        answer=str(q.get("answer") or "").strip()
        analysis=str(q.get("analysis") or "").strip()
        year=int(q["source"][:4]) if kind=="真" else 0
        if year and not 2017<=year<=2026:
            continue
        if not answer or not analysis or q.get("figureSvg") or len(question)<5:
            continue
        if re.search(r"如图|图中|下图|图所示|下列图|图示|见图|下表|表中数据|https?://|<svg|\\includegraphics|!\[",question):
            continue
        if code=="bio" and re.search("病毒|病原|接种|培养|转基因|克隆|工程菌|质粒|基因工程|细菌|疫苗|发酵|微生物",question+analysis):
            continue
        if code=="chem" and re.search("爆炸|制备|合成路线|实验步骤|实验操作",question):
            continue
        signature=re.sub(r"\s","",question+str(q.get("options") or ""))
        if signature in seen:
            continue
        seen.add(signature)
        if kind=="真":
            label=topic(code,question)
        else:
            label=(q.get("knowledgePoints") or ["综合"])[0][:55]
        yield [i,label,level(question,answer,analysis,q.get("difficultyStars")),year,q.get("grade") or 0]


def collect(src, cache):
    cache.mkdir(parents=True,exist_ok=True)
    packs=[]
    for folder,repo,rev,groups in [
        ("banks",BANK,BREV,["banks/taxonomy/taxonomy*.json","banks/gaokao/gaokao*.json"]),
        ("math",MATH,MREV,[f"content/{y}/*.tex" for y in range(2017,2027)])]:
        base=src/folder
        actual=subprocess.check_output(["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()
        if actual!=rev:
            raise ValueError("来源版本不符")
        for group in groups:
            for p in sorted(base.glob(group)):
                rel=p.relative_to(base).as_posix()
                raw=normalize(p.read_bytes())
                if p.suffix==".tex":
                    kind="卷"
                    year=int(p.parent.name)
                    code,stage="math","普高"
                    name=re.search(r"\\chapter\{([^}]+)\}",raw.decode("utf-8-sig"))[1].strip()
                    key="g"+str(year)+"-"+p.stem
                else:
                    kind="真" if p.name.startswith("gaokao") else "练"
                    first=json.loads(raw)["questions"][0]
                    code,stage=SUBJECT[first["subjectKey"]],STAGE[first["stage"]]
                    if code=="math" and kind=="真":
                        continue  # one source for maths to avoid duplicate counting
                    key=p.stem
                    name=json.loads(raw)["meta"]["title"]
                    year=0
                rows=list(candidates(code,raw,kind))
                if not rows:
                    continue
                digest=sha256(raw).hexdigest()
                target=cache/(digest+".pack")
                if not target.exists():
                    target.write_bytes(raw)
                meta=dict(id=key,stage=stage,code=code,kind=kind,title=name,year=year,
                          url=f"https://raw.githubusercontent.com/{repo}/{rev}/{rel}",sha=digest,rows=rows)
                verified(target,meta)
                packs.append(meta)
    return packs


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--checkouts",type=Path,required=True)
    ap.add_argument("--root",type=Path,default=Path.home()/".ck12/library")
    ap.add_argument("--reindex",action="store_true")
    args=ap.parse_args()
    target=(args.root/"packs").resolve()
    if ROOT in target.parents or ROOT==target:
        ap.error("题包应放在仓库外")
    packs=collect(args.checkouts.resolve(),target)
    if args.reindex:
        (ROOT/"data/packs.json").write_text(json.dumps(packs,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8",newline="\n")
    elif packs!=dataset("packs"):
        raise ValueError("题包与发布清单不符")
    for kind in ("卷","真","练"):
        items=[p for p in packs if p["kind"]==kind]
        print(kind,len(items),sum(len(p["rows"]) for p in items),Counter(r[3] or p["year"] for p in items for r in p["rows"]))


if __name__=="__main__":
    main()
