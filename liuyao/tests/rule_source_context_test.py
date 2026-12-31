"""压档规则要指向实际判断及适用边界，避免非空行仍落错章或只引定义。"""
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("rule_id, book, context", [
    ("liuyao.hex_liuhe", "增删卜易", {
        -2: "卦逢六合者即如天地否卦内外六爻自相和合是也",
        0: "然必用神有气相宜，用若失陷无益",
    }),
    ("liuyao.hex_liuchong", "增删卜易", {
        0: "必兼用神而言，用神旺虽冲不破",
    }),
    ("liuyao.zhu_xiang_shou_shang", "卜筮全书", {
        0: "次观主象，怕逢克害刑冲",
        1: "主象即病人",
        2: "若得世爻生合，旁爻扶持",
    }),
])
def test_rule_source_judgment_and_limits(rule_id, book, context):
    rules = json.loads((ROOT / "rules/registry.json").read_text(encoding="utf-8"))["rules"]
    source, = (r["source"] for r in rules if r["rule_id"] == rule_id)
    assert source["book"] == book
    edition, number = source["locator"].rsplit(":", 1)
    lines = (ROOT / "data/sources" / edition).read_text(encoding="utf-8").splitlines()
    for offset, excerpt in context.items():
        index = int(number) - 1 + offset
        assert 0 <= index < len(lines)
        assert excerpt in lines[index], (rule_id, edition, index + 1, excerpt)
