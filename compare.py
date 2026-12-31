"""Filename parsing and channel comparison logic."""
import re
from collections import defaultdict

QUALITY = re.compile(r"\b(2160p|1440p|1080p|720p|576p|480p|360p|4k)\b", re.I)
EPISODE = re.compile(r"\bS(\d{1,2})\s*[-._ ]*\s*E(?:P)?\s*(\d{1,4})\b", re.I)
TAGS = re.compile(r"\[[^\]]*\]|\([^)]*\)|@\w+")
EXT = re.compile(r"\.(mkv|mp4|avi|mov|webm|zip|rar|7z|srt|ass)$", re.I)


def clean(text):
    return " ".join(re.sub(r"[\W_]+", " ", text).lower().split())


def parse(name):
    """Return (episode_key, quality). The key ignores quality and tags."""
    base = EXT.sub("", name.strip())
    found = QUALITY.search(base)
    quality = found.group(1).lower() if found else ""
    episode = EPISODE.search(base)
    if episode:
        title = clean(TAGS.sub(" ", base[:episode.start()]))
        return (title, int(episode.group(1)), int(episode.group(2))), quality
    title = clean(QUALITY.sub(" ", TAGS.sub(" ", base)))
    return (title or clean(base), None, None), quality


def group(files):
    """files: iterable of (name, link)."""
    result = defaultdict(list)
    for name, link in files:
        key, quality = parse(name)
        result[key].append((quality, name, link))
    return result


def build_report(source, mine):
    src, dst = group(source), group(mine)
    extra, missing, dupes = [], [], []
    for key in sorted(set(src) | set(dst), key=str):
        a, b = src.get(key, []), dst.get(key, [])
        if len(b) > len(a):
            extra.append((len(b) - len(a), len(a), b))
        elif len(a) > len(b):
            missing.append((len(a) - len(b), len(b), a))
        by_quality = defaultdict(list)
        for item in b:
            by_quality[item[0]].append(item)
        dupes += [v for v in by_quality.values() if len(v) > 1]

    lines = [f"Source files: {sum(map(len, src.values()))}",
             f"Your files: {sum(map(len, dst.values()))}", ""]
    for title, rows, other in (("EXTRA IN YOUR CHANNEL", extra, "source"),
                               ("MISSING FROM YOUR CHANNEL", missing, "yours")):
        lines.append(f"=== {title} ({sum(r[0] for r in rows)}) ===")
        for diff, other_count, items in rows:
            lines.append(f"{diff} more here ({other} has {other_count}):")
            lines += [f"  {n}  {l}" for _, n, l in items]
        lines.append("")
    lines.append(f"=== DUPLICATES IN YOUR CHANNEL ({len(dupes)} groups) ===")
    for items in dupes:
        lines += [f"  {n}  {l}" for _, n, l in items] + [""]
    return "\n".join(lines)
