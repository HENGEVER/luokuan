"""把一张成品变成检查图：手机里多大、更小、灰度、眯眼看、黑剪影，拼在一张上。需要 Pillow。
用法：python thumbs.py 海报.png [--out 检查.png]"""
import argparse
import sys

宽们 = (240, 160, 80)      # 群里的缩略图、双列信息流、列表小图
主宽 = 420                 # 灰度、模糊、剪影各多宽
边 = 24


def main():
    p = argparse.ArgumentParser()
    p.add_argument("图")
    p.add_argument("--out", default="检查.png")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    try:
        from PIL import Image, ImageFilter
    except ImportError:
        sys.exit("需要 Pillow。没有的话，用任意看图软件缩小、去色看也行。")
    原 = Image.open(a.图).convert("RGB")
    缩 = lambda w: 原.resize((w, max(1, round(原.height * w / 原.width))), Image.Resampling.LANCZOS)
    大 = 缩(主宽)
    灰 = 大.convert("L")
    亮 = sorted(灰.tobytes())
    中 = 亮[len(亮) // 2]
    影 = 灰.point(lambda v: 0 if abs(v - 中) > 28 else 255)      # 和画面中间调差得多的，涂黑
    排 = [大, 灰, 大.filter(ImageFilter.GaussianBlur(主宽 / 45)), 影] + [缩(w) for w in 宽们]
    板 = Image.new("RGB", (sum(x.width + 边 for x in 排) + 边, max(x.height for x in 排) + 边 * 2), (128, 128, 128))
    x = 边
    for 图 in 排:
        板.paste(图.convert("RGB"), (x, 边))
        x += 图.width + 边
    板.save(a.out)
    暗, 明 = 亮[len(亮) // 20], 亮[-len(亮) // 20]
    print(f"{a.out}，从左到右：原图、灰度、眯眼、剪影、{'、'.join(map(str, 宽们))} 像素宽")
    print(f"灰度的明暗跨度 {明 - 暗}（0–255）" + ("，偏平，主角可能立不住" if 明 - 暗 < 90 else ""))
    print("剪影按明暗差涂黑，花底会碎，碎了就只看另外几张。")
    print("对着图问：灰度里主角还在吗？眯眼时最重的那块是主角吗？最小那张认得出是什么吗？")


main()
