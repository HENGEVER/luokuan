"""检查成片：规格、冻帧、黑帧、切点、响度，并导出三类图。只需要 ffmpeg。
用法：python film.py 成片.mp4 [--out 目录] [--gap 3.0] [--strip 3.2-4.0] [--cut 0.12] [--at 3.2,7.8]
--strip：把这一段的每一帧都导出来，看快动作；最多 48 帧。
--cut：画面突变多大算切点，越小越灵敏。--at：手工给切点时间，不再自动找。
ffmpeg 不在 PATH 时，用环境变量 FFMPEG 指到 ffmpeg 可执行文件。"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

切点阈值 = .12      # 画面突变多大算切点，还要比前后几帧高出三倍才算
冻帧秒 = 1.0        # 静止多久才报
每张格数 = 24       # 接触表最多几格
切点上限 = 24       # 最多导出几个切点的帧条


def 找工具():
    找 = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not 找:      # Windows 上 winget 装的常常不在 PATH
        有 = glob.glob(os.path.expanduser("~/AppData/Local/Microsoft/WinGet/Packages/*FFmpeg*/**/ffmpeg.exe"), recursive=True)
        找 = 有[0] if 有 else None
    if not 找:
        sys.exit("没找到 ffmpeg。装好后重试，或设置环境变量 FFMPEG。")
    return 找, os.path.join(os.path.dirname(找), "ffprobe" + (".exe" if 找.lower().endswith(".exe") else ""))


def 跑(参):
    r = subprocess.run([str(x) for x in 参], capture_output=True, text=True, encoding="utf8", errors="replace")
    return r.stdout + r.stderr


def 秒数(文, 名):
    return [float(x) for x in re.findall(名 + r"[:=]\s*(-?[\d.]+)", 文)]


def 找切点(时, 分, 阈):
    """突变分数要够高，还要是前后几帧里的尖峰，免得把快动作当成切换"""
    出 = []
    for i, (t, s) in enumerate(zip(时, 分)):
        邻 = sorted(分[max(0, i - 4):i] + 分[i + 1:i + 5])
        平 = 邻[len(邻) // 2] if 邻 else 0
        if t > .2 and s >= 阈 and s >= 平 * 3 and s == max(分[max(0, i - 2):i + 3]):
            出.append((t, s))
    return 出


def main():
    p = argparse.ArgumentParser()
    p.add_argument("片")
    p.add_argument("--out", default="看")
    p.add_argument("--gap", type=float, default=0, help="接触表每隔几秒取一格，默认自动")
    p.add_argument("--strip", default="", help="起-止秒，例如 3.2-4.0")
    p.add_argument("--cut", type=float, default=切点阈值)
    p.add_argument("--at", default="", help="手工给切点秒数，逗号隔开")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    if not os.path.isfile(a.片):
        sys.exit(f"没有这个文件：{a.片}")
    ff, probe = 找工具()
    os.makedirs(a.out, exist_ok=True)
    信 = json.loads(subprocess.run([probe, "-v", "error", "-show_streams", "-show_format", "-of", "json", a.片], capture_output=True, text=True, encoding="utf8").stdout)
    画 = next(s for s in 信["streams"] if s["codec_type"] == "video")
    有声 = any(s["codec_type"] == "audio" for s in 信["streams"])
    长 = float(信["format"]["duration"])
    上, 下 = map(int, 画["avg_frame_rate"].split("/"))
    帧率 = 上 / 下
    print(f"规格：{画['width']}x{画['height']}，{帧率:.2f} 帧，{长:.2f} 秒，{'有' if 有声 else '没有'}声音")

    # 三项检查各跑一遍，互不依赖
    任务 = {
        "冻": [ff, "-hide_banner", "-i", a.片, "-an", "-vf", f"freezedetect=n=-60dB:d={冻帧秒}", "-f", "null", "-"],
        "切": [ff, "-hide_banner", "-i", a.片, "-an", "-vf", f"scale=320:-2,select='gte(scene,0)',metadata=print", "-f", "null", "-"],
        "黑": [ff, "-hide_banner", "-i", a.片, "-an", "-vf", "blackdetect=d=0.1:pix_th=0.06", "-f", "null", "-"],
    }
    if 有声:
        任务["响"] = [ff, "-hide_banner", "-i", a.片, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]
    with ThreadPoolExecutor(4) as 池:
        出 = dict(zip(任务, 池.map(跑, 任务.values())))

    起, 停 = 秒数(出["冻"], "freeze_start"), 秒数(出["冻"], "freeze_end")
    停 += [长] * (len(起) - len(停))
    print("静止段：", "，".join(f"{x:.1f}–{y:.1f} 秒" for x, y in zip(起, 停)) or "没有")
    黑 = list(zip(秒数(出["黑"], "black_start"), 秒数(出["黑"], "black_end")))
    print("黑屏段：", "，".join(f"{x:.1f}–{y:.1f} 秒" for x, y in 黑) or "没有")
    点 = 找切点(秒数(出["切"], "pts_time"), 秒数(出["切"], "scene_score"), a.cut)
    切 = [float(x) for x in a.at.split(",")] if a.at else [t for t, _ in 点]
    分 = {t: s for t, s in 点}
    print(f"切点 {len(切)} 个：", "，".join(f"{x:.2f}" + (f"（{分[x]:.2f}）" if x in 分 else "") for x in 切) or f"没检出。同色调的硬切可能漏掉，对着接触表数一遍，或用 --cut {a.cut / 2:.2f} 重跑")
    if 切:
        print("明暗接近的硬切测不出来，对着接触表再数一遍；漏了就用 --at 手工给")
        段 = [y - x for x, y in zip([0] + 切, 切 + [长])]
        print(f"最长一镜 {max(段):.1f} 秒，最短 {min(段):.1f} 秒")
    if 有声:
        尾 = 出["响"][出["响"].rfind("Summary"):]
        取 = lambda 式: (re.search(式, 尾) or [None, "?"])[1]
        print(f"响度：{取(r'I:\s*(-?[\d.]+|-inf)')} LUFS（社媒约 -14），真峰值 {取(r'Peak:\s*(-?[\d.]+|-inf)')} dBTP（不高于 -1）")

    隔 = a.gap or max(.5, 长 / 每张格数)
    格 = max(1, min(每张格数 * 4, int(长 / 隔 + .999)))
    列 = 8 if 画["height"] >= 画["width"] else 6
    图 = [[ff, "-v", "error", "-y", "-i", a.片, "-vf", f"fps=1/{隔}:round=down:start_time=0,scale=240:-2,tile={列}x{-(-格 // 列)}:padding=4", "-frames:v", "1", f"{a.out}/接触表.png"],
          [ff, "-v", "error", "-y", "-i", a.片, "-frames:v", "1", f"{a.out}/首帧.png"]]
    for 名, t in (("开头", 0), ("中间", 长 / 2), ("结尾", max(0, 长 - .5))):
        图.append([ff, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", a.片, "-vf", "scale=360:-2", "-frames:v", "1", f"{a.out}/手机宽度_{名}.png"])
    if a.strip:
        始, 末 = map(float, a.strip.split("-"))
        帧数 = max(1, min(48, round((末 - 始) * 帧率)))
        图.append([ff, "-v", "error", "-y", "-ss", f"{始:.3f}", "-i", a.片, "-vf", f"scale=240:-2,tile=8x{-(-帧数 // 8)}:nb_frames={帧数}:padding=4", "-frames:v", "1", f"{a.out}/连续帧_{a.strip}.png"])
    for i, t in enumerate(切[:切点上限]):
        始 = max(0, t - 3.5 / 帧率)
        图.append([ff, "-v", "error", "-y", "-ss", f"{始:.4f}", "-i", a.片, "-vf", "scale=300:-2,tile=6x1:padding=4", "-frames:v", "1", f"{a.out}/切点{i + 1:02d}_{t:.2f}秒.png"])
    with ThreadPoolExecutor(4) as 池:
        错 = [x for x in 池.map(跑, 图) if x.strip()]
    print(f"接触表每格隔 {隔:.2f} 秒；切点帧条是切点前三帧和后三帧。图在 {os.path.abspath(a.out)}")
    if len(切) > 切点上限:
        print(f"切点太多，只导出前 {切点上限} 个")
    if 错:
        print("导图时有报错：", 错[0][:300])


main()
