"""668 批：取用匹配文本去重（门类与问句同文时不再拼两遍）回归齿。

背景：案例库把 topic 与 question 同文存两遍，拼接后「背景天气不夺所问天气」的
剥离去重判据失效，「因晴占何日雨」仍按「晴」取子孙（WS025／WS027）。
断言：同文两参数与单参数必须同解；背景天气仍让位于所问天气。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from engine.pipeline.step2 import _decide_use_god  # noqa: E402


def _god(cat, q):
    return _decide_use_god(cat, q)[0]


CHECKS = [
    ("因晴占何日雨，同文两参 → 父母（所问是雨）", _god("因晴占何日雨", "因晴占何日雨"), "父母"),
    ("因晴占何日雨，只给问句 → 父母", _god("", "因晴占何日雨"), "父母"),
    ("占何日雨，同文两参 → 父母", _god("占何日雨", "占何日雨"), "父母"),
    ("占何日阴 → 子孙（占晴用子孙）", _god("占何日阴", "占何日阴"), "子孙"),
    ("纯占病无主体 → 世爻（自占病）", _god("疾病", "占病"), "世爻"),
    ("占父病 → 父母（关系法则）", _god("疾病", "占父病"), "父母"),
]

if __name__ == "__main__":
    ok = 0
    for name, got, want in CHECKS:
        if got == want:
            ok += 1
        else:
            print(f"FAIL {name}: 实得 {got} 期望 {want}")
    print(f"Passed: {ok}/{len(CHECKS)}")
    sys.exit(0 if ok == len(CHECKS) else 1)
