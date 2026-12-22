"""把中文字体裁成只剩用到的字，存成 woff，几 MB 变几十 KB。不用装依赖。
用法：python subset.py 字体.ttf 页面.html 输出.woff     （用字从文件里数，html、txt、js 都行）
只支持 TrueType 轮廓（glyf）的字体；可变字体只留默认字重。裁剪前先核对字体授权。"""
import re
import struct
import sys
import zlib

留表 = ("cmap", "glyf", "head", "hhea", "hmtx", "loca", "maxp", "name", "OS/2", "post", "cvt ", "fpgm", "prep")
u16 = lambda b, p: struct.unpack_from(">H", b, p)[0]
u32 = lambda b, p: struct.unpack_from(">I", b, p)[0]


def 读表(d):
    if d[:4] == b"ttcf":
        sys.exit("这是字体合集（ttc），请换成单个 ttf。")
    表 = {}
    for i in range(u16(d, 4)):
        名, _, 位, 长 = struct.unpack_from(">4sIII", d, 12 + i * 16)
        表[名.decode()] = d[位:位 + 长]
    if "glyf" not in 表:
        sys.exit("这个字体是 CFF 轮廓，本脚本裁不了。换 TrueType 版，或装 fontTools 用 pyftsubset。")
    return 表


def 查字形(cm, 要):
    """字符 → 字形号，认第 4 和第 12 两种格式"""
    映 = {}
    for i in range(u16(cm, 2)):
        o = u32(cm, 8 + i * 8)
        式 = u16(cm, o)
        if 式 == 12:
            for k in range(u32(cm, o + 12)):
                起, 止, 首 = struct.unpack_from(">III", cm, o + 16 + k * 12)
                映.update({c: 首 + c - 起 for c in 要 if 起 <= c <= 止})
        elif 式 == 4:
            段 = u16(cm, o + 6) // 2
            终, 始, 差, 偏 = o + 14, o + 16 + 段 * 2, o + 16 + 段 * 4, o + 16 + 段 * 6
            for c in 要:
                k = next((k for k in range(段) if c <= u16(cm, 终 + k * 2)), None)
                if k is None or c < u16(cm, 始 + k * 2):
                    continue
                移 = u16(cm, 偏 + k * 2)
                g = c if not 移 else u16(cm, 偏 + k * 2 + 移 + (c - u16(cm, 始 + k * 2)) * 2)
                if g:
                    映.setdefault(c, (g + u16(cm, 差 + k * 2)) & 65535)
    return {c: g for c, g in 映.items() if g}


def 裁字形(表, 用):
    """只留用到的字形；拼合字形会带上它的零件"""
    数 = u16(表["maxp"], 4)
    长 = u16(表["head"], 50)
    位 = [u32(表["loca"], i * 4) if 长 else u16(表["loca"], i * 2) * 2 for i in range(数 + 1)]
    gl, 留, 待 = 表["glyf"], set(), [0, *用]
    while 待:
        g = 待.pop()
        if g in 留:
            continue
        留.add(g)
        b = gl[位[g]:位[g + 1]]
        p, 旗 = 10, 32 if len(b) > 10 and b[0] >= 128 else 0      # 轮廓数为负，就是拼合字形
        while 旗 & 32:
            旗 = u16(b, p)
            待.append(u16(b, p + 2))
            p += 4 + (4 if 旗 & 1 else 2) + (2 if 旗 & 8 else 4 if 旗 & 64 else 8 if 旗 & 128 else 0)
    新, 新位 = bytearray(), []
    for g in range(数):
        新位.append(len(新))
        if g in 留:
            新 += gl[位[g]:位[g + 1]]
            新 += b"\0" * (-len(新) % 4)
    新位.append(len(新))
    表["glyf"], 表["loca"] = bytes(新), struct.pack(f">{数 + 1}I", *新位)
    表["head"] = 表["head"][:50] + b"\0\1" + 表["head"][52:]


def 写woff(表, 出):
    名 = sorted(k for k in 表 if k in 留表)
    头, 体, 位, 总 = b"", b"", 44 + 20 * len(名), 12 + 16 * len(名)
    for k in 名:
        原 = 表[k]
        压 = zlib.compress(原, 9)
        压 = 压 if len(压) < len(原) else 原
        满 = 原 + b"\0" * (-len(原) % 4)
        和 = sum(struct.unpack(f">{len(满) // 4}I", 满)) & 0xFFFFFFFF
        头 += struct.pack(">4sIIII", k.encode(), 位, len(压), len(原), 和)
        压 += b"\0" * (-len(压) % 4)
        体, 位, 总 = 体 + 压, 位 + len(压), 总 + len(满)
    with open(出, "wb") as f:
        f.write(struct.pack(">4sIIHHIHHIIIII", b"wOFF", 0x10000, 位, len(名), 0, 总, 1, 0, 0, 0, 0, 0, 0) + 头 + 体)
    return 位


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    源, 文, 出 = sys.argv[1:]
    内 = re.sub(r"base64,[A-Za-z0-9+/=]+", "", open(文, encoding="utf8").read())
    要 = {ord(c) for c in 内 if ord(c) > 126} | set(range(32, 127))
    表 = 读表(open(源, "rb").read())
    映 = 查字形(表["cmap"], 要)
    缺 = "".join(chr(c) for c in sorted(要 - set(映)) if ord("一") <= c <= ord("鿿"))
    裁字形(表, 映.values())
    组 = sorted(映.items())
    表["cmap"] = struct.pack(">HHHHI", 0, 1, 3, 10, 12) + struct.pack(">HHIII", 12, 0, 16 + 12 * len(组), 0, len(组)) + b"".join(struct.pack(">III", c, c, g) for c, g in 组)
    if "post" in 表:
        表["post"] = struct.pack(">I", 0x30000) + 表["post"][4:32]
    大 = 写woff(表, 出)
    print("提醒：标点挤压、字距、等宽数字这些特性已经丢掉，请重新截图看断行。")
    print(f"{出}：{len(映)} 个字，{大 // 1024} KB" + ("；这是可变字体，只留了默认字重（常常是最细的），要粗的请换单独的粗体文件" if "fvar" in 表 else ""))
    if 缺:
        print("字体里没有这些字，会掉到后备字体：", 缺)


main()
