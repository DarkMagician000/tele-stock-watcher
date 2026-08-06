"""Chay: python test.py  (khong can Telegram, khong can .env that)"""
import os
from types import SimpleNamespace

# main.py doc config luc import -> nap gia tri gia truoc
os.environ.update(
    TG_API_ID="1", TG_API_HASH="x", TG_TARGET="a_bot", TG_ITEM="Widget Pro 500"
)

from main import ITEM, STEPS, find_button, parse_stock  # noqa: E402

# so bi boc trong markdown **n**, va tieng Viet co dau
SAMPLE = """📦 **Kho hàng hiện tại**

🧠 Sản phẩm A - BH24H: **0**
💎 Widget Pro 500 credit - BH24h: **2**
🎬 Sản phẩm B Full BH: **102**"""

s = parse_stock(SAMPLE)
assert s == {
    "🧠 Sản phẩm A - BH24H": 0,
    "💎 Widget Pro 500 credit - BH24h": 2,
    "🎬 Sản phẩm B Full BH": 102,
}, s
# chi bat ITEM, khong dinh san pham khac dang con 102
matched = [k for k, v in s.items() if v > 0 and ITEM.lower() in k.lower()]
assert matched == ["💎 Widget Pro 500 credit - BH24h"], matched
assert not [k for k, v in parse_stock("💎 Widget Pro 500: **0**").items() if v > 0]
assert parse_stock("📦 **Kho hàng hiện tại**") == {}


def fake(*rows):
    return SimpleNamespace(
        buttons=[[SimpleNamespace(text=t) for t in row] for row in rows]
    )


ITEM_BTN = f"💎 {ITEM} credit - BH24h"
BANK_BTN = "🏦 Thanh toán Bank • 29k"  # gia thay doi theo mon, matcher phai bo qua

item_menu = fake([ITEM_BTN], ["❌ Đóng"])
qty_menu = fake(["1", "2"], ["✏️ Nhập số khác"], ["⬅️ Quay lại", "❌ Đóng"])
pay_menu = fake(
    [BANK_BTN],
    ["💵 USDT BEP20 • 1.116 USDT"],
    ["💛 Binance Pay • 1.116 USDT"],
    ["💰 Trừ ví • 29k"],
    ["⬅️ Quay lại sản phẩm"],
    ["🏠 Quay lại menu"],
)

# moi buoc khop dung 1 nut, va la nut mong doi
for (label, match), menu, want in zip(STEPS, [item_menu, qty_menu, pay_menu],
                                      [ITEM_BTN, "1", BANK_BTN]):
    hits = [b.text for row in menu.buttons for b in row if match(b.text.strip())]
    assert hits == [want], (label, hits)

# nut Bank khop bat ke gia bao nhieu
bank = STEPS[2][1]
assert all(bank(t) for t in ("🏦 Thanh toán Bank • 29k", "🏦 Thanh toán Bank • 1.5tr",
                             "🏦 Thanh toán Bank"))
assert not bank("⬅️ Quay lại sản phẩm")

# khong khop nham: "1" khong duoc dinh "Quay lại" hay "Nhập số khác"
assert find_button(pay_menu, lambda t: t == "1") is None
assert find_button(qty_menu, STEPS[0][1]) is None
assert find_button(SimpleNamespace(buttons=None), lambda t: True) is None

print("ok")
