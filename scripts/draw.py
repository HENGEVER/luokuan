"""从合题的候选里抽一个，免得每次都选最稳的。
用法：python draw.py 候选A 候选B 候选C"""
import secrets
import sys

候选 = sys.argv[1:]
if len(候选) < 2:
    sys.exit("至少给两个都合题的候选，例如：python draw.py 工单 车票 调音台")
print("抽中：", secrets.choice(候选))
