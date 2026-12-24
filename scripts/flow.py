"""把每次都要重复的活串起来：开工、检查、送审、收工。挑主意、定样子还是人来。

python flow.py start  作品目录 --type 答辩      建目录和开工卡，说要读哪几份手册
python flow.py check  作品目录 [文件]           按文件类型自动渲染和检查，写 看/报告.md
python flow.py review 作品目录                  备好给评审的材料和提示词，不带开工卡
python flow.py finish 作品目录                  对一遍还差什么，给出记账用的两行
python flow.py status 作品目录                  说现在在哪一步，下一步做什么

作品目录里：plan.md 开工卡，材料/ 真材料，源/ 源文件，成品/ 要交的，看/ 检查用的图。
步骤是从文件看出来的，中断了、换个会话，跑一次 status 就能接着做。"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

本 = Path(__file__).resolve().parent
手册 = 本.parent / "references"
子目录 = ("材料", "源", "成品", "看")

# 类型：要读的手册，网页类截图的尺寸
类型 = {
    "答辩": (["defense", "slides-docs", "words", "type-color"], "1920x1080"),
    "PPT": (["slides-docs", "words", "type-color"], "1920x1080"),
    "海报": (["poster-print", "words", "type-color"], "1080x1440"),
    "社媒": (["social", "words", "type-color"], "1080x1440"),
    "视频": (["motion", "transitions", "words"], "1080x1920"),
    "网页": (["web", "words", "type-color"], "1440x900,390x844"),
    "界面": (["product-ui", "type-color"], "1440x900,390x844"),
    "品牌": (["brand", "type-color"], "1440x900"),
    "图表": (["dataviz", "type-color"], "1080x1440"),
    "三维": (["three-d"], "1440x900"),
}
图片 = {".png", ".jpg", ".jpeg", ".webp"}
视频 = {".mp4", ".mov", ".webm"}
能查 = 图片 | 视频 | {".html", ".pptx"}

# PPT 的底线，字号按 13.33 英寸宽算
正文下限 = {"答辩": 24, "PPT": 14}
标签下限 = {"答辩": 14, "PPT": 10}
注脚 = {"答辩": 18, "PPT": 12}         # 不大于这个字号的算出处、条件、代码，不按正文要求
等宽字 = re.compile(r"mono|consol|courier|cascadia", re.I)
每页字上限 = {"答辩": 120, "PPT": 220}


def 抽框(文件, 标记):
    """从手册里取标记后面的第一个代码框，免得同一段话写两份"""
    文 = 文件.read_text(encoding="utf8")
    return re.search(r"```\w*\n(.*?)```", 文[文.index(标记):], re.S).group(1).strip()


def 读行(文, 名):
    m = re.search(rf"^{名}[^：\n]*：[ \t]*(.*)$", 文, re.M)
    return m.group(1).strip() if m else ""


def 查类型(目录):
    卡 = 目录 / "plan.md"
    名 = 读行(卡.read_text(encoding="utf8"), "类型") if 卡.exists() else ""
    return 名 if 名 in 类型 else "PPT"


def 成品们(目录):
    夹 = 目录 / "成品"
    return sorted((f for f in 夹.rglob("*") if f.suffix.lower() in 能查), key=lambda f: f.stat().st_mtime) if 夹.exists() else []


def 跑(参):
    r = subprocess.run([str(x) for x in 参], capture_output=True, text=True, encoding="utf8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def 空格们(文):
    """开工卡里冒号后面还空着的行；下面接着写了内容的不算"""
    行 = 文.splitlines()
    return [x.rstrip("：") for i, x in enumerate(行)
            if x.endswith("：") and not x.startswith(("#", "-", " ")) and not (i + 1 < len(行) and re.match(r"\s*(-|\d+[.、])", 行[i + 1]))]


# ---------- 开工 ----------
def 开工(目录, 类):
    for 名 in 子目录:
        (目录 / 名).mkdir(parents=True, exist_ok=True)
    卡 = 目录 / "plan.md"
    if 卡.exists():
        print(f"开工卡已经有了，没有动它：{卡}")
    else:
        框 = re.sub(r"：（[^）\n]*）", "：", 抽框(本.parent / "SKILL.md", "写开工卡"))
        框 = re.sub(r"：[^：\n]*(换个同类|圈一个|写全|哪一档|能判对错|借什么)[^\n]*", "：", 框)
        卡.write_text(f"# 开工卡\n\n类型：{类}\n任务原话：\n{框}\n", encoding="utf8")
        print(f"建好了：{目录}")
    有 = [手册 / f"{m}.md" for m in ["taste", *类型[类][0]] if (手册 / f"{m}.md").exists()]
    print("先读：\n" + "\n".join(f"  {f}" for f in 有))
    print("动手前先打开三到五件真人做的同类作品，写进开工卡（找法见 gallery.md，用户给过的在工作区的 参考图/）。\n然后照 ask.md 问清楚，把开工卡填满，真材料放进 材料/。")


# ---------- 检查 ----------
def 拼墙(图们, 出, 列=4, 宽=480):
    from PIL import Image
    小 = []
    for f in 图们:
        im = Image.open(f).convert("RGB")
        小.append(im.resize((宽, round(im.height * 宽 / im.width))))
    高, 行 = max(i.height for i in 小), (len(小) + 列 - 1) // 列
    板 = Image.new("RGB", (列 * (宽 + 12) + 12, 行 * (高 + 12) + 12), (128, 128, 128))
    for i, im in enumerate(小):
        板.paste(im, (12 + i % 列 * (宽 + 12), 12 + i // 列 * (高 + 12)))
    板.save(出)


def 量幻灯(数, 类):
    """字太小、溢出、出界、字太多、字体太杂、占位字"""
    报, 倍 = [], 960 / 数["width"]
    页字, 字体 = {}, set()
    for r in 数["rows"]:
        短 = re.sub(r"\s+", " ", r["text"]).strip()[:16]
        处 = f"第 {r['page']} 页“{短}”"
        小 = r["min"] * 倍
        代码 = bool(等宽字.search(r["font"] or ""))
        if not 代码:
            页字[r["page"]] = 页字.get(r["page"], 0) + len(re.sub(r"\s", "", r["text"]))
        字体.add(r["fontCJK"] if re.search(r"[\u4e00-\u9fff]", r["text"]) else r["font"])
        if 小 < 标签下限[类]:
            报.append(f"字太小：{处} {小:.0f}pt")
        elif 注脚[类] < 小 < 正文下限[类] and len(短) > 14 and not 代码:
            报.append(f"整句话偏小：{处} {小:.0f}pt，正文至少 {正文下限[类]}pt")
        if r["kind"] == "text" and (r["th"] > r["h"] + 4 or r["tw"] > r["w"] + 4):
            报.append(f"字超出文本框：{处}")
        if r["tx"] < -2 or r["ty"] < -2 or r["tx"] + r["tw"] > 数["width"] + 2 or r["ty"] + r["th"] > 数["height"] + 2:
            报.append(f"字出了页面：{处}")
        if re.search(r"待补|单击此处|lorem|xxx|TODO", r["text"], re.I):
            报.append(f"占位字还在：{处}")
    报 += [f"字太多：第 {p} 页 {n} 个字，先删或拆页" for p, n in sorted(页字.items()) if n > 每页字上限[类]]
    if len(字体) > 3:
        报.append("字体太杂：" + "、".join(sorted(filter(None, 字体))))
    空 = [str(i + 1) for i, n in enumerate(数["notes"]) if not n.strip()]
    if 类 == "答辩" and 空:
        报.append(f"没有讲稿备注：第 {'、'.join(空)} 页")
    return 报


def 总览(目录):
    """几份 PPT 并排成一张图，一行一份，给用户挑"""
    from PIL import Image
    行 = [sorted((目录 / "看" / f.stem).glob("p[0-9]*.png")) for f in 成品们(目录) if f.suffix.lower() == ".pptx"]
    行 = [r for r in 行 if r]
    if len(行) < 2:
        return
    宽, 高 = 640, 360
    板 = Image.new("RGB", (max(map(len, 行)) * (宽 + 16) + 16, len(行) * (高 + 40) + 40), (236, 237, 238))
    for y, 一行 in enumerate(行):
        for x, f in enumerate(一行):
            板.paste(Image.open(f).convert("RGB").resize((宽, 高)), (16 + x * (宽 + 16), 40 + y * (高 + 40)))
    板.save(目录 / "看" / "并排.png")


def 查幻灯(文件, 出, 类):
    if sys.platform != "win32":
        return ["没查：这个脚本要用 Windows 上的 PowerPoint 渲染。改用 LibreOffice 转 PDF 后逐页看。"]
    码, 话 = 跑(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", 本 / "ppt.ps1", "-Pptx", 文件, "-Out", 出])
    if 码 or not (出 / "measure.json").exists():
        return ["没查成：" + 话[-400:]]
    数 = json.loads((出 / "measure.json").read_text(encoding="utf8"))
    拼墙(sorted(出.glob("p[0-9]*.png")), 出 / "全部页面.png")
    return [f"共 {数['pages']} 页"] + (量幻灯(数, 类) or ["工具没报问题"])


def 查一件(文件, 出, 类, 页数):
    尾 = 文件.suffix.lower()
    if 尾 == ".pptx":
        return 查幻灯(文件, 出, 类 if 类 in 正文下限 else "PPT")
    if 尾 == ".html":
        参 = ["node", 本 / "look.mjs", 文件, "--out", 出, "--size", 类型[类][1]]
        参 += ["--pages", 页数] if 页数 > 1 else ["--full"]
    elif 尾 in 视频:
        参 = [sys.executable, 本 / "film.py", 文件, "--out", 出]
    else:
        参 = [sys.executable, 本 / "thumbs.py", 文件, "--out", 出 / "检查.png"] + (["--logo"] if 类 == "品牌" else [])
    码, 话 = 跑(参)
    return ([f"检查脚本出错，退出码 {码}"] if 码 else []) + 话.splitlines()


def 检查(目录, 指定, 页数):
    类 = 查类型(目录)
    要查 = [Path(指定).resolve()] if 指定 else 成品们(目录)
    if not 要查:
        sys.exit("成品/ 里还没有能查的文件（html、pptx、图片、视频）。")
    文 = [f"# 检查报告\n\n{datetime.now():%Y-%m-%d %H:%M}，类型：{类}。工具只报线索，好不好看要打开图看。"]
    for f in 要查:
        出 = 目录 / "看" / f.stem
        if 出.exists():
            shutil.rmtree(出)       # 只清这一件上次的检查图
        出.mkdir(parents=True)
        文.append(f"\n## {f.name}\n\n图在 `{出}`\n\n" + "\n".join(f"- {x}" for x in 查一件(f, 出, 类, 页数) if x.strip()))
    总览(目录)
    (目录 / "看" / "报告.md").write_text("\n".join(文) + "\n", encoding="utf8")
    print("\n".join(文))


# ---------- 送审 ----------
def 送审(目录):
    卡 = (目录 / "plan.md").read_text(encoding="utf8")
    if not (目录 / "看" / "报告.md").exists():
        sys.exit("还没检查过，先跑 check。")
    件 = [str(f) for f in 成品们(目录)]
    图 = [str(f) for f in sorted((目录 / "看").rglob("*")) if f.suffix.lower() in 图片]
    话 = 抽框(手册 / "review.md", "给评审的话")
    换 = {"<任务原话>": 读行(卡, "任务原话") or "（开工卡里没写，先补上）",
         "<一句>": 读行(卡, "给谁"),
         "<目录>": str(目录 / "看" / "评审抽帧")}
    for 旧, 新 in 换.items():
        话 = 话.replace(旧, 新)
    话 = 话.replace("作品：<路径，全部打开看；", "作品：见最后的清单，全部打开看（")
    话 = 话.replace("抽的图放到 " + 换["<目录>"] + ">", "抽的图放到 " + 换["<目录>"] + "）")
    话 += "\n\n只看作品，不翻开工卡、源文件和代码，不改别的文件，不再开别的代理。\n\n成品：\n" + "\n".join(件) + "\n\n检查时导出的图：\n" + "\n".join(图)
    出 = 目录 / "看" / "给评审的话.md"
    出.write_text(话 + "\n", encoding="utf8")
    print(f"提示词写好了：{出}\n开一个新代理，把这份原样给它。它的回话存成 看/评审.md。")


# ---------- 进度和收工 ----------
def 还差(目录):
    卡, 件 = 目录 / "plan.md", 成品们(目录)
    if not 卡.exists():
        return [("开工", "没有开工卡，跑 start")]
    差 = []
    空 = 空格们(卡.read_text(encoding="utf8"))
    if 空:
        差.append(("开工卡", "还空着：" + "；".join(空)))
    if not 件:
        return 差 + [("粗版", "成品/ 里还没有东西。先做最难的那一处，做完跑 check")]
    新 = 件[-1].stat().st_mtime
    for 名, 做 in (("报告.md", "跑 check，再打开图看"), ("评审.md", "跑 review，请一个新代理看")):
        f = 目录 / "看" / 名
        if not f.exists():
            差.append((名, "还没做：" + 做))
        elif f.stat().st_mtime < 新:
            差.append((名, "成品后来又改过，这份是旧的：" + 做))
    return 差


def 进度(目录):
    差 = 还差(目录)
    print("\n".join(f"{名}｜{话}" for 名, 话 in 差) if 差 else "都齐了，可以跑 finish。")


def 收工(目录):
    差, 卡 = 还差(目录), (目录 / "plan.md").read_text(encoding="utf8")
    print("成品：\n" + "\n".join(f"  {f}" for f in 成品们(目录)))
    if 差:
        print("\n这些没做，交付时照实说：\n" + "\n".join(f"  {名}｜{话}" for 名, 话 in 差))
    今 = f"{datetime.now():%Y年%m月%d日}"
    print(f"\n填好后加进 taste.md 的“用过的外观”：\n| {今} | {目录.name} | 底色和强调色 | 标题字和它长在哪 | 版式骨架 | 主角 |")
    print(f"\n看完记住什么：{读行(卡, '看完记住什么') or '（开工卡没写）'}\n用户这次的原话，喜欢的和不喜欢的，也记进 taste.md。")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("做", choices=["start", "check", "review", "finish", "status"])
    p.add_argument("目录")
    p.add_argument("文件", nargs="?", help="check 时只查这一件")
    p.add_argument("--type", default="PPT", choices=list(类型))
    p.add_argument("--pages", type=int, default=1, help="网页幻灯的页数")
    a = p.parse_args()
    目录 = Path(a.目录).resolve()
    if a.做 != "start" and not (目录 / "plan.md").exists():
        sys.exit(f"{目录} 里没有 plan.md，先跑 start。")
    {"start": lambda: 开工(目录, a.type), "check": lambda: 检查(目录, a.文件, a.pages),
     "review": lambda: 送审(目录), "finish": lambda: 收工(目录), "status": lambda: 进度(目录)}[a.做]()


main()
