"""Weekly trend scan: what's doing unusually well in our niche on YouTube right now.

    python tools/trend_scan.py            writes social/_trends/latest.md (+ a dated .json)

For each channel in brand/trends.json it reads YouTube's free public feed (the channel's latest 15
videos with view counts; no key, no login) and finds OUTLIERS: videos from the last `window_days`
whose views are at least `min_multiplier` times that channel's usual (median). A video that does 5x
a channel's normal is a topic or format people want right now. It also lists recent videos whose
titles touch our topic (AI, robots, tech) whatever their numbers.

The Saturday social team reads latest.md as inspiration for topics and formats. It never copies.
Run by tools/weekly_social.py before the team plans; a failure here never stops the week.
"""
import datetime
import json
import pathlib
import statistics
import sys
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "social" / "_trends"
NS = {"a": "http://www.w3.org/2005/Atom", "m": "http://search.yahoo.com/mrss/", "yt": "http://www.youtube.com/xml/schemas/2015"}


def feed(channel_id):
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (brightbyte-trends)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        root = ET.fromstring(r.read())
    vids = []
    for e in root.findall("a:entry", NS):
        stats = e.find("m:group/m:community/m:statistics", NS)
        link = e.find("a:link", NS).get("href", "")
        vids.append({
            "title": (e.findtext("a:title", "", NS) or "").strip(),
            "url": link,
            "short": "/shorts/" in link,
            "published": e.findtext("a:published", "", NS)[:10],
            "views": int(stats.get("views", 0)) if stats is not None else 0,
        })
    return vids


def scan():
    cfg = json.loads((ROOT / "brand" / "trends.json").read_text(encoding="utf-8-sig"))
    today = datetime.date.today()
    since = today - datetime.timedelta(days=cfg.get("window_days", 90))
    words = [w.lower() for w in cfg.get("topic_words", [])]
    outliers, topical, failed = [], [], []
    for ch in cfg["channels"]:
        try:
            vids = feed(ch["id"])
        except Exception as e:  # noqa: BLE001  (one dead channel never stops the scan)
            failed.append(f"{ch['name']} ({str(e)[:60]})")
            continue
        views = [v["views"] for v in vids if v["views"]]
        if len(views) < 4:
            continue
        usual = statistics.median(views)
        for v in vids:
            if v["published"] < since.isoformat():
                continue
            v = dict(v, channel=ch["name"], group=ch.get("group", ""), usual=int(usual),
                     x=round(v["views"] / usual, 1) if usual else 0)
            if v["x"] >= cfg.get("min_multiplier", 2.5) and v["views"] >= cfg.get("min_views", 1000):
                outliers.append(v)
            t = f" {v['title'].lower()} "
            if any(f" {w} " in t or f" {w}," in t or f" {w}?" in t or f" {w}:" in t for w in words):
                topical.append(v)
    def capped(vids, per_channel, total):     # one busy channel shouldn't fill the whole list
        seen, keep = {}, []
        for v in vids:
            seen[v["channel"]] = seen.get(v["channel"], 0) + 1
            if seen[v["channel"]] <= per_channel:
                keep.append(v)
        return keep[:total]
    outliers.sort(key=lambda v: v["x"], reverse=True)
    topical.sort(key=lambda v: v["views"], reverse=True)
    return {"date": today.isoformat(), "window_from": since.isoformat(), "channels": len(cfg["channels"]),
            "outliers": capped(outliers, 3, 15), "topical": capped(topical, 2, 10), "failed": failed}


def brief(r):
    def line(v):
        kind = "Short" if v["short"] else "video"
        return (f"- **{v['x']}x** {v['channel']} ({v['group']}), {kind}: \"{v['title']}\": "
                f"{v['views']:,} views vs. usual {v['usual']:,} ({v['published']}) {v['url']}")
    out = [f"# What's working in our niche (scanned {r['date']})", "",
           f"From {r['channels']} kids' learning, read-aloud, kids' tech and teacher channels on YouTube: "
           f"videos since {r['window_from']} that did far better than that channel's usual.",
           "Use these for topics, hooks and formats that people want right now. Never copy a title, "
           "a character or a look; translate the idea into Pip and Remi and the house.", "",
           "## Outliers (views compared to the channel's usual)"]
    out += [line(v) for v in r["outliers"]] or ["- None this week (nothing beat its channel's usual by enough)."]
    out += ["", "## Recent videos about AI, robots or tech in this niche"]
    out += [f"- {v['channel']}: \"{v['title']}\": {v['views']:,} views ({v['published']}) {v['url']}"
            for v in r["topical"]] or ["- None in the window."]
    if r["failed"]:
        out += ["", "Couldn't read: " + "; ".join(r["failed"])]
    return "\n".join(out) + "\n"


def main():
    r = scan()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{r['date']}.json").write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "latest.md").write_text(brief(r), encoding="utf-8")
    print(f"trend scan: {len(r['outliers'])} outliers, {len(r['topical'])} on-topic videos, "
          f"{len(r['failed'])} channel(s) unreadable -> social/_trends/latest.md")


if __name__ == "__main__":
    sys.exit(main())
