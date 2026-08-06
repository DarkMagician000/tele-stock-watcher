import asyncio
import os

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.errors import FloodWaitError
from telethon.tl.functions.account import UpdateNotifySettingsRequest
from telethon.tl.types import InputPeerNotifySettings

load_dotenv()

API_ID = int(os.environ["TG_API_ID"])
API_HASH = os.environ["TG_API_HASH"]
TARGET = os.environ["TG_TARGET"]
ITEM = os.environ["TG_ITEM"]  # khop chuoi con, khong phan biet hoa thuong
INTERVAL = int(os.environ.get("TG_INTERVAL", 60))
DEBUG = bool(os.environ.get("TG_DEBUG"))


def find_button(msg, match):
    """Button dau tien thoa match(text). None neu khong co."""
    for row in msg.buttons or []:
        for btn in row:
            if match(btn.text.strip()):
                return btn
    return None


async def next_msg(conv):
    """Bot khi thi sua tin cu, khi thi gui tin moi -> lay cai nao den truoc."""
    tasks = [asyncio.ensure_future(c) for c in (conv.get_edit(), conv.get_response())]
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for t in pending:
        t.cancel()
    return done.pop().result()


# Chuoi click: (mo ta, ham khop text button)
STEPS = [
    ("san pham", lambda t: ITEM.lower() in t.lower()),
    ("so luong 1", lambda t: t == "1"),
    ("thanh toan bank", lambda t: "thanh toán bank" in t.lower()),
]


async def buy(conv):
    """/buy -> san pham -> so luong 1 -> Thanh toan Bank -> tra ve tin QR."""
    await conv.send_message("/buy")
    msg = await conv.get_response()

    for label, match in STEPS:
        btn = find_button(msg, match)
        if btn is None:
            print(f"khong tim thay nut '{label}', dung lai. Co:",
                  [b.text for row in msg.buttons or [] for b in row])
            return None
        await btn.click()
        msg = await next_msg(conv)
    return msg


def parse_stock(text):
    """'🧠 Ten san pham: **3**' -> {'Ten san pham': 3}"""
    stock = {}
    for line in text.replace("*", "").splitlines():
        name, sep, qty = line.rpartition(":")
        if sep and qty.strip().isdigit():
            stock[name.strip()] = int(qty.strip())
    return stock


async def main():
    async with TelegramClient("session", API_ID, API_HASH) as client:
        # tat thong bao chat nay tren moi thiet bi (mute vinh vien)
        await client(UpdateNotifySettingsRequest(
            peer=await client.get_input_entity(TARGET),
            settings=InputPeerNotifySettings(mute_until=2**31 - 1),
        ))
        while True:
            try:
                async with client.conversation(TARGET, timeout=30) as conv:
                    await conv.send_message("/stock")
                    reply = await conv.get_response()
                    stock = parse_stock(reply.text)
                    if DEBUG:
                        print("--- raw ---", reply.text, "--- parsed ---",
                              stock, sep="\n")

                    available = {
                        k: v for k, v in stock.items()
                        if v > 0 and ITEM.lower() in k.lower()
                    }
                    if available:
                        print("\a CON HANG:", available)
                        qr = await buy(conv)
                        if qr:
                            print(qr.text)
                            path = await qr.download_media("qr.png")
                            if path:
                                os.startfile(path)  # mo QR bang app anh mac dinh
                        return  # dung lai, khong mua lap
            except FloodWaitError as e:
                print(f"flood wait {e.seconds}s")
                await asyncio.sleep(e.seconds)
                continue
            except asyncio.TimeoutError:
                print("khong co phan hoi")

            await asyncio.sleep(INTERVAL)


if __name__ == "__main__":
    asyncio.run(main())
