"""Filename parsing and channel comparison logic."""
import re
from collections import defaultdict

QUALITY = re.compile(r"\b(2160p|1440p|1080p|720p|576p|480p|360p|4k)\b", re.I)
TAGS = re.compile(r"\[[^\]]*\]?|@\w+")
EXT = re.compile(r"\.(mkv|mp4|avi|mov|webm|zip|rar|7z|srt|ass)$", re.I)
# Matches "S01E02", "S-01 - E02", "Ep - 001", "- E01", "E52" and "- 027 -".
EPISODE = re.compile(
    r"(?:\bS\s*-?\s*(\d{1,2})\s*[-._ ]*\s*E(?:P)?|\bEP\s*[-.]?|\bE|\s-(?=\s*\d+\s*(?:-|$)))"
    r"\s*(\d{1,4})\b(?!\s*\))", re.I)
# Different names used for the same show (spaces removed, lowercase).
ALIASES = {
    "rankingofkingsthetreasurechestofcourage": "rankingofkings",
    "thelegendofvoxmachina": "legendofvoxmachina",
}


def clean(text):
    return "".join(re.sub(r"[\W_]+", " ", text).lower().split())


def strip_name(name):
    base = EXT.sub("", name.strip())
    return " ".join(QUALITY.sub(" ", TAGS.sub(" ", base)).split()).strip(" -")


def parse(name):
    """Return (title, season or None, episode or None). Quality and tags are ignored."""
    base = strip_name(name)
    match = EPISODE.search(base)
    if not match:
        title = clean(base)
        return ALIASES.get(title, title), None, None
    title = clean(base[:match.start()])
    season = int(match.group(1)) if match.group(1) else None
    return ALIASES.get(title, title), season, int(match.group(2))


def group(files, absolute):
    result = defaultdict(list)
    for name, link in files:
        title, season, episode = parse(name)
        if title in absolute:
            season = None
        elif season is None and episode is not None:
            season = 1
        result[(title, season, episode)].append((name, link))
    return result


def build_report(source, mine):
    # A show numbered without seasons anywhere is compared by episode number only.
    absolute = {t for t, s, e in (parse(n) for n, _ in source + mine)
                if s is None and e is not None}
    src, dst = group(source, absolute), group(mine, absolute)
    extra, missing, dupes = [], [], []
    for key in sorted(set(src) | set(dst), key=str):
        a, b = src.get(key, []), dst.get(key, [])
        extra += b[len(a):]
        missing += a[len(b):]
        same_name = defaultdict(list)
        for name, link in b:
            same_name[strip_name(name).lower()].append((name, link))
        for label, copies in same_name.items():
            if len(copies) > 1:
                originals = [f for f in a if strip_name(f[0]).lower() == label]
                dupes.append((copies, originals or a))

    lines = [f"Source files: {len(source)}", f"Your files: {len(mine)}", ""]
    for title, items in (("EXTRA IN YOUR CHANNEL", extra),
                         ("MISSING FROM YOUR CHANNEL", missing)):
        lines.append(f"=== {title} ({len(items)}) ===")
        lines += [f"  {n}  {l}" for n, l in items] + [""]
    lines.append(f"=== DUPLICATES IN YOUR CHANNEL ({len(dupes)} groups) ===")
    for copies, originals in dupes:
        lines.append("Yours:")
        lines += [f"  {n}  {l}" for n, l in copies]
        lines.append("Source:")
        lines += [f"  {n}  {l}" for n, l in originals] + [""]
    return "\n".join(lines)
