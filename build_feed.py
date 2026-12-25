#!/usr/bin/env python3
"""NEWSラジオ Podcast フィード生成（ジャンル別3番組）.

使い方:
  python3 build_feed.py --base-url https://<user>.github.io/<repo>

catalog.json の shows / episodes から、各番組の podcast.xml と index.html を
生成する。番組の配置:
  - general （総合）: サイト直下。初回公開時のフィードURLとGUIDを変えないため
    （フォロー済みの番組を壊さない）。
  - it / game: サブディレクトリ。
enclosure の length は実ファイルのバイト数を使う (Apple の検証で一致が必須).
"""
import argparse, json, os, sys
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
JST = timezone(timedelta(hours=9))

COMMON = {"language": "ja", "author": "Mai"}


def rfc2822(date_str, time_str="06:30"):
    dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M").replace(tzinfo=JST)
    return format_datetime(dt.astimezone(timezone.utc), usegmt=True)


def guid_for(ep):
    # general は初回公開時の GUID 形式 (news-radio-<date>) を維持する
    if ep["genre"] == "general":
        return f"news-radio-{ep['date']}"
    return f"{ep['genre']}-news-radio-{ep['date']}"


def build_show(base, show, episodes, all_shows):
    genre = show["genre"]
    path = show["path"]
    show_dir = os.path.join(HERE, path) if path else HERE
    show_base = f"{base}/{path}" if path else base
    feed_url = f"{show_base}/podcast.xml"
    art_url = f"{show_base}/artwork.png"

    items, rows = [], []
    for ep in sorted(episodes, key=lambda e: e["date"], reverse=True):
        mp3 = os.path.join(show_dir, "episodes", ep["file"])
        if not os.path.exists(mp3):
            sys.exit(f"missing episode file: {mp3}")
        size = os.path.getsize(mp3)
        url = f"{show_base}/episodes/{ep['file']}"
        dur = int(ep["duration_sec"])
        items.append(f"""    <item>
      <title>{escape(ep['title'])}</title>
      <description>{escape(ep['description'])}</description>
      <pubDate>{rfc2822(ep['date'])}</pubDate>
      <enclosure url="{url}" length="{size}" type="audio/mpeg"/>
      <guid isPermaLink="false">{guid_for(ep)}</guid>
      <itunes:duration>{dur // 60}:{dur % 60:02d}</itunes:duration>
      <itunes:author>{escape(ep['narrator'])}</itunes:author>
      <itunes:explicit>false</itunes:explicit>
    </item>""")
        rows.append(
            f'<li><a href="episodes/{escape(ep["file"])}">{escape(ep["title"])}</a>'
            f" — {escape(ep['description'])}</li>"
        )

    if show.get("subcategory"):
        cat = (f'<itunes:category text="{escape(show["category"])}">'
               f'<itunes:category text="{escape(show["subcategory"])}"/></itunes:category>')
    else:
        cat = f'<itunes:category text="{escape(show["category"])}"/>'

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"
  xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"
  xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{escape(show['title'])}</title>
    <link>{show_base}/</link>
    <description>{escape(show['description'])}</description>
    <language>{COMMON['language']}</language>
    <itunes:author>{COMMON['author']}</itunes:author>
    <itunes:summary>{escape(show['description'])}</itunes:summary>
    <itunes:explicit>false</itunes:explicit>
    <itunes:block>Yes</itunes:block>
    <itunes:image href="{art_url}"/>
    {cat}
    <image>
      <url>{art_url}</url>
      <title>{escape(show['title'])}</title>
      <link>{show_base}/</link>
    </image>
    <atom:link href="{feed_url}" rel="self" type="application/rss+xml"/>
{chr(10).join(items)}
  </channel>
</rss>
"""
    with open(os.path.join(show_dir, "podcast.xml"), "w", encoding="utf-8") as f:
        f.write(xml)

    others = []
    for s in all_shows:
        if s["genre"] == genre:
            continue
        s_base = f"{base}/{s['path']}" if s["path"] else base
        others.append(
            f'<li><a href="{s_base}/">{escape(s["title"])}</a>'
            f'（フィード: <a href="{s_base}/podcast.xml">{s_base}/podcast.xml</a>）</li>'
        )
    html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="robots" content="noindex,nofollow">
<title>{escape(show['title'])}</title></head>
<body>
<h1>{escape(show['title'])}</h1>
<img src="artwork.png" alt="" width="200">
<p>{escape(show['description'])}</p>
<p>フィード: <a href="podcast.xml">{feed_url}</a></p>
<h2>エピソード</h2>
<ul>
{chr(10).join(rows)}
</ul>
<h2>ほかの番組</h2>
<ul>
{chr(10).join(others)}
</ul>
</body></html>
"""
    with open(os.path.join(show_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print(f"built {genre}: {len(episodes)} episode(s) -> {feed_url}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True, help="末尾スラッシュなしの公開ベースURL")
    args = ap.parse_args()
    base = args.base_url.rstrip("/")

    with open(os.path.join(HERE, "catalog.json"), encoding="utf-8") as f:
        catalog = json.load(f)
    from datetime import date as _date
    today = _date.today()
    cutoff = (today - timedelta(days=14)).isoformat()
    shows = catalog["shows"]
    for show in shows:
        eps = [e for e in catalog["episodes"]
               if e["genre"] == show["genre"] and e["date"] >= cutoff]
        build_show(base, show, eps, shows)


if __name__ == "__main__":
    main()
