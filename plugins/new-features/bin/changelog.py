#!/usr/bin/env python3
"""Print Claude Code changelog entries from the last N days.

Source of content: the official CHANGELOG.md in anthropics/claude-code.
The changelog has no dates, so release dates come from the GitHub releases API
(tag -> published_at). Versions without a known date are listed separately.

usage: changelog.py [DAYS] [OUT_FILE]    (DAYS default 30)

The full text is large (about 20 KB per version), so it is written to OUT_FILE
(default: a temp file) and only an index is printed to stdout.
"""
import json, os, re, sys, tempfile, urllib.request
from datetime import datetime, timedelta, timezone

CHANGELOG = "https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md"
RELEASES = "https://api.github.com/repos/anthropics/claude-code/releases?per_page=100&page={}"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "new-features-skill"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def release_dates(pages=3):
    dates = {}
    for p in range(1, pages + 1):
        try:
            items = json.loads(get(RELEASES.format(p)))
        except Exception as e:  # rate limit, offline
            print(f"(release dates unavailable: {e})", file=sys.stderr)
            break
        if not isinstance(items, list) or not items:
            break
        for r in items:
            dates[r["tag_name"].lstrip("v")] = r["published_at"][:10]
    return dates


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 30
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
    text = get(CHANGELOG)
    dates = release_dates()

    # Split into "## <version>" sections; changelog is newest first.
    parts = re.split(r"^## (\d+\.\d+\.\d+)\s*$", text, flags=re.M)
    sections = list(zip(parts[1::2], parts[2::2]))

    out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        tempfile.gettempdir(), f"claude-code-changelog-{days}d.md")
    out = [f"# Claude Code changes since {cutoff} (last {days} days)\n"]
    index = []
    shown = unknown = 0
    for ver, body in sections:
        d = dates.get(ver)
        if d is None:
            # Newest versions may be missing from the API; stop once we are past
            # the newest dated version we know about.
            if shown or any(dates):
                unknown += 1
                if unknown > 3:
                    break
            out.append(f"## {ver} (date unknown)\n{body.strip()}\n")
            index.append(f"{ver}  date unknown  {body.count(chr(10) + '- ')} items")
            shown += 1
            continue
        if d < cutoff:
            break
        out.append(f"## {ver} ({d})\n{body.strip()}\n")
        index.append(f"{ver}  {d}  {body.count(chr(10) + '- ')} items")
        shown += 1
    if not shown:
        print("No versions found in this window.")
        return
    with open(out_path, "w") as f:
        f.write("\n".join(out))
    print(f"Source: {CHANGELOG}")
    print(f"Window: {cutoff} to today; {shown} versions; full text in {out_path} "
          f"({os.path.getsize(out_path) // 1024} KB)")
    print("\n".join(index))


if __name__ == "__main__":
    main()
