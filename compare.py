"""Photo comparison: same image first, then same caption."""
import re

NOISE = re.compile(
    r"https?://\S+|t\.me/\S+|@\w+|\b(2160p|1440p|1080p|720p|576p|480p|360p|4k)\b", re.I)


def caption_key(caption):
    return " ".join(re.sub(r"[\W_]+", " ", NOISE.sub(" ", caption)).lower().split())


def match(source, mine, key):
    """Pair items one to one and return what is left on each side."""
    pool = {}
    for item in source:
        if key(item):
            pool.setdefault(key(item), []).append(item)
    used, left = set(), []
    for item in mine:
        if pool.get(key(item)):
            used.add(id(pool[key(item)].pop(0)))
        else:
            left.append(item)
    return [i for i in source if id(i) not in used], left


def build_report(source, mine):
    """source and mine: lists of (unique_id, caption, link)."""
    missing, extra = match(source, mine, lambda p: p[0])
    missing, extra = match(missing, extra, lambda p: caption_key(p[1]))
    lines = [f"Source photos: {len(source)}", f"Your photos: {len(mine)}", ""]
    for title, items in (("MISSING FROM YOUR CHANNEL", missing),
                         ("EXTRA IN YOUR CHANNEL", extra)):
        lines.append(f"=== {title} ({len(items)}) ===")
        for _, caption, link in items:
            first = caption.strip().split("\n")[0][:80] or "(no caption)"
            lines.append(f"  {first}  {link}")
        lines.append("")
    return "\n".join(lines)
