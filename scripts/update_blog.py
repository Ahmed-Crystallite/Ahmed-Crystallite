"""Replace the blog list in README.md with the latest posts from the Kodevane RSS feed."""

import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

FEED_URL = "https://kodevane.com/blog/rss.xml"
README = Path(__file__).resolve().parent.parent / "README.md"
POST_COUNT = 5
BLOCK = re.compile(r"(<!-- blog:start -->\n).*?(<!-- blog:end -->)", re.DOTALL)


def fetch_posts() -> list[str]:
    request = urllib.request.Request(FEED_URL, headers={"User-Agent": "profile-readme-updater"})
    with urllib.request.urlopen(request, timeout=30) as response:
        root = ET.fromstring(response.read())

    lines = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link.startswith("https://kodevane.com/"):
            continue
        # Square brackets would break the Markdown link text.
        title = title.replace("[", "(").replace("]", ")")
        line = f"- [{title}]({link})"
        # pubDate is optional in RSS: list the post without a date rather than fail the run.
        try:
            published = parsedate_to_datetime(item.findtext("pubDate") or "")
            line += f" ({published.day} {published:%b %Y})"
        except (TypeError, ValueError):
            pass
        lines.append(line)
        if len(lines) == POST_COUNT:
            break
    return lines


def main() -> int:
    posts = fetch_posts()
    if not posts:
        # Keep the old list rather than publish an empty section.
        print("Feed returned no posts; README left unchanged.", file=sys.stderr)
        return 1

    text = README.read_text(encoding="utf-8")
    if not BLOCK.search(text):
        print("Blog markers not found in README.md.", file=sys.stderr)
        return 1

    updated = BLOCK.sub(lambda m: m.group(1) + "\n".join(posts) + "\n" + m.group(2), text)
    README.write_text(updated, encoding="utf-8")
    print("\n".join(posts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
