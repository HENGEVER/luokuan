"""用本机的 Codex 出图：python photo.py 提示词.txt --out 目录 [--ref 样板.png ...] [--edit 原图.png]
--ref 只学光和颜色；--edit 在原图上改，提示词写“只改这一样，其余不动”。
要先装好并登录 Codex。会用掉 ChatGPT 额度，提示词会发给 OpenAI，别写私人信息。"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

上限秒 = 900
规矩 = ("Use only the built-in image_gen tool. Do not run other tools, edit files or write code. "
      "Make one image per item below. After generating, print the saved file path of every image, one per line.\n\n")


def 主():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("提示词")
    p.add_argument("--out", required=True)
    p.add_argument("--ref", nargs="*", default=[], help="当样板的图，只学光和颜色")
    p.add_argument("--edit", help="要改的原图")
    a = p.parse_args()
    程序 = shutil.which("codex")
    if not 程序:
        sys.exit("没找到 codex。没装就换成授权照片，或自己拍。")
    出 = Path(a.out).resolve()
    出.mkdir(parents=True, exist_ok=True)
    话 = 规矩 + Path(a.提示词).read_text(encoding="utf-8-sig")
    if a.edit:
        话 += "\n\nThe first attached image is the edit target: change only what is asked, keep everything else identical."
    if a.ref:
        话 += f"\n\nThe {'other ' if a.edit else ''}attached images are style references: match their light, color and grain, not their objects."
    参 = [程序, "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only", "-C", str(出)]
    for 图 in ([a.edit] if a.edit else []) + a.ref:
        参 += ["-i", str(Path(图).resolve())]
    r = subprocess.run(参 + ["-"], input=话, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=上限秒)
    找到 = []
    for 行 in re.findall(r"^.*generated_images.*\.(?:png|jpg|jpeg|webp)", r.stdout + "\n" + r.stderr, re.M):
        f = Path(行.strip().strip("`- "))
        if f.exists() and f not in 找到:
            找到.append(f)
    if not 找到:
        sys.exit("没出成图：\n" + (r.stdout + r.stderr)[-1200:])
    号 = 1
    for f in 找到:
        while (出 / f"图{号}{f.suffix}").exists():      # 不盖掉以前的
            号 += 1
        新 = 出 / f"图{号}{f.suffix}"
        shutil.copy(f, 新)
        print(新)


主()
