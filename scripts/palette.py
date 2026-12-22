"""从图片里取色，或算两个颜色的对比度。取色需要 Pillow。
用法：python palette.py 图片.png [几个颜色]
      python palette.py "#1a1a1a" "#f5f5f0" """
import re
import sys

默认数量 = 8


def 转数(色):
    色 = 色.lstrip("#")
    if len(色) == 3:
        色 = "".join(c * 2 for c in 色)
    return [int(色[i:i + 2], 16) for i in (0, 2, 4)]


def 亮度(rgb):
    线 = [v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4 for v in rgb]
    return .2126 * 线[0] + .7152 * 线[1] + .0722 * 线[2]


def 对比(a, b):
    高, 低 = sorted((亮度(a), 亮度(b)), reverse=True)
    return (高 + .05) / (低 + .05)


def 取色(路径, 数量):
    try:
        from PIL import Image
    except ImportError:
        sys.exit("取色需要 Pillow。没有的话，用任意取色器从图里挑也行。")
    图 = Image.open(路径).convert("RGBA")
    图.thumbnail((400, 400), Image.Resampling.NEAREST)      # 不插值，免得混出图里没有的颜色
    点 = [p[:3] for p in zip(*[iter(图.tobytes())] * 4) if p[3] > 128]      # 透明的地方不算
    if not 点:
        sys.exit("这张图全是透明的。")
    图 = Image.new("RGB", (len(点), 1))
    图.putdata(点)
    小 = 图.quantize(数量, method=Image.Quantize.MEDIANCUT, kmeans=数量).convert("RGB")
    总 = 小.width * 小.height
    print("占比    色值      配白字  配黑字")
    for n, c in sorted(小.getcolors(总), reverse=True):
        print(f"{n / 总:5.1%}  #{c[0]:02x}{c[1]:02x}{c[2]:02x}  {对比(c, (255, 255, 255)):5.1f}  {对比(c, (0, 0, 0)):5.1f}")


参 = sys.argv[1:]
是色 = lambda s: re.fullmatch(r"#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", s)
if len(参) == 2 and all(map(是色, 参)):
    r = 对比(*map(转数, 参))
    print(f"对比度 {r:.2f}：正文{'够' if r >= 4.5 else '不够'}（4.5），大字{'够' if r >= 3 else '不够'}（3）")
elif 参:
    取色(参[0], int(参[1]) if len(参) > 1 else 默认数量)
else:
    sys.exit(__doc__)
