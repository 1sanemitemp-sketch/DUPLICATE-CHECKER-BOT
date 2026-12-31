import asyncio
import io
import os
import re

from pyrogram import Client, filters, idle
from pyrogram.errors import FloodWait

from compare import build_report

OWNER_ID = int(os.environ["OWNER_ID"])
app = Client("dupbot", api_id=int(os.environ["API_ID"]),
             api_hash=os.environ["API_HASH"],
             bot_token=os.environ["BOT_TOKEN"], in_memory=True)
owner = filters.private & filters.user(OWNER_ID)
state = {}
lock = asyncio.Lock()


def channel_ref(message):
    """Get (chat_id, message_id) from a forwarded post or a post link."""
    origin = getattr(message, "forward_origin", None)
    chat = getattr(message, "forward_from_chat", None) or getattr(origin, "chat", None)
    msg_id = (getattr(message, "forward_from_message_id", None)
              or getattr(origin, "message_id", None))
    if chat and msg_id:
        return chat.id, msg_id
    link = re.search(r"t\.me/(?:c/(\d+)|(\w+))/(?:\d+/)?(\d+)", message.text or "")
    if link:
        private, public, msg_id = link.groups()
        return (int("-100" + private) if private else public), int(msg_id)
    return None


async def scan(chat_id, last_id, label, status):
    files = []
    for start in range(1, last_id + 1, 200):
        ids = list(range(start, min(start + 200, last_id + 1)))
        while True:
            try:
                messages = await app.get_messages(chat_id, ids)
                break
            except FloodWait as wait:
                await asyncio.sleep(wait.value + 1)
        for m in messages:
            media = m.document or m.video
            if not media:
                continue
            name = media.file_name or (m.caption or "").split("\n")[0] or f"unnamed {m.id}"
            files.append((name, m.link))
        if (start // 200) % 10 == 0:
            try:
                await status.edit_text(f"Scanning {label}: {ids[-1]}/{last_id}, {len(files)} files")
            except Exception:
                pass
        await asyncio.sleep(1)
    return files


@app.on_message(owner & filters.command(["start", "reset"]))
async def start(_, message):
    state.clear()
    await message.reply_text(
        "Add me as admin in both channels.\n\n"
        "1. Forward the LAST post of the SOURCE channel (or send its link).\n"
        "2. Forward the LAST post of YOUR channel (or send its link).")


@app.on_message(owner & ~filters.command(["start", "reset"]))
async def collect(_, message):
    if lock.locked():
        return await message.reply_text("A scan is already running.")
    ref = channel_ref(message)
    if not ref:
        return await message.reply_text("Forward a channel post or send a post link.")
    if "source" not in state:
        state["source"] = ref
        return await message.reply_text("Source saved. Now send the last post of YOUR channel.")
    source = state.pop("source")
    async with lock:
        status = await message.reply_text("Starting scan...")
        try:
            a = await scan(*source, "source", status)
            b = await scan(*ref, "your channel", status)
        except Exception as error:
            return await status.edit_text(
                f"Scan failed: {error}\nCheck that I am admin in both channels, then /reset.")
        report = io.BytesIO(build_report(a, b).encode("utf-8"))
        report.name = "report.txt"
        await message.reply_document(report, caption=f"Source: {len(a)} files\nYours: {len(b)} files")


async def main():
    await app.start()
    await idle()
    await app.stop()


if __name__ == "__main__":
    app.run(main())
