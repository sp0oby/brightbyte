"""Weekly results: how our own posts did, so next week's plan keeps what works.

    python tools/social_results.py           writes social/_results/latest.md (+ a dated .json)

Reads every Buffer post id the autopilot recorded (social/*/buffer.json), asks Buffer for each sent
post's numbers (views or impressions, reach, average watch time, saves, shares, clicks, engagement)
and joins them with what the post was (day, kind, hook) from that week's week.json. Looks at posts
sent in the last 28 days. Buffer: read-only queries, BUFFER_API_KEY from .env (never printed).

The Saturday social team reads latest.md before planning: more of what earned views, saves and
clicks; less of what didn't. Run by tools/weekly_social.py; a failure here never stops the week.
"""
import datetime
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import buffer_queue as bq  # noqa: E402  (env_key, gql)

ROOT = bq.ROOT
SOCIAL = ROOT / "social"
OUT = SOCIAL / "_results"
DAYS = 28
KIND = {"machine": "Which machine is it?", "printable": "free printable", "book_page": "from the book",
        "episode": "library video", "launch": "first post"}
NAMES = {"tiktok": "TikTok", "instagram": "Instagram", "pinterest": "Pinterest"}
Q = """query($id: PostId!) { post(input: { id: $id }) {
  status sentAt channelService externalLink text metrics { type value } } }"""


def posts():
    """Every recorded post: label, Buffer id, and what it was."""
    for bj in sorted(SOCIAL.glob("*/buffer.json")):
        wd = bj.parent
        week = {}
        wf = wd / "week.json"
        if wf.exists():
            week = {p["day"]: p for p in json.loads(wf.read_text(encoding="utf-8-sig")).get("posts", [])}
        for label, pid in json.loads(bj.read_text(encoding="utf-8")).items():
            day = label.split()[0].lower()
            p = week.get(day, {})
            kind = p.get("kind") or ("launch" if wd.name.startswith("launch") else "")
            yield {"folder": wd.name, "label": label, "id": pid, "day": day, "kind": kind,
                   "hook": p.get("hook", ""), "episode": p.get("episode", "")}


def collect():
    key = bq.env_key()
    if not key:
        raise SystemExit("no BUFFER_API_KEY in .env")
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=DAYS)
    rows = []
    for p in posts():
        try:
            post = bq.gql(key, Q, {"id": p["id"]})["post"]
        except SystemExit:
            continue                                   # deleted in Buffer, or not ours any more
        if not post or post.get("status") != "sent" or not post.get("sentAt"):
            continue
        sent = datetime.datetime.fromisoformat(post["sentAt"].replace("Z", "+00:00"))
        if sent < since:
            continue
        m = {x["type"]: x["value"] for x in (post.get("metrics") or [])}
        rows.append(dict(p, platform=post["channelService"], sent=post["sentAt"][:10], link=post.get("externalLink") or "",
                         hook=p["hook"] or (post.get("text") or "").split("\n")[0][:80],
                         views=int(m.get("views") or m.get("impressions") or 0), reach=int(m.get("reach") or 0),
                         watch=round(m.get("averageTimeWatched") or 0, 1), saves=int(m.get("saves") or 0),
                         shares=int(m.get("shares") or 0), clicks=int(m.get("clicks") or 0),
                         comments=int(m.get("comments") or 0), likes=int(m.get("reactions") or 0),
                         eng=round(m.get("engagementRate") or 0, 1)))
    return rows


def report(rows):
    today = datetime.date.today().isoformat()
    out = [f"# How our posts did (last {DAYS} days, checked {today})", ""]
    if not rows:
        return "\n".join(out + ["No sent posts with numbers yet. Plan from the brand and the trends for now."]) + "\n"
    out.append("Plan more of what earned views, saves, shares and clicks; less of what didn't. Early numbers "
               "are small and noisy: read them as hints, not verdicts, until a format has 3+ posts.")
    for plat in sorted({r["platform"] for r in rows}):
        rs = [r for r in rows if r["platform"] == plat]
        out += ["", f"## {NAMES.get(plat, plat.title())} ({len(rs)} posts, median views {int(statistics.median(r['views'] for r in rs)):,})"]
        by_kind = {}
        for r in rs:
            by_kind.setdefault(KIND.get(r["kind"], r["kind"] or "other"), []).append(r)
        out.append("By kind (median views): " + "; ".join(
            f"{k} {int(statistics.median(x['views'] for x in v)):,} ({len(v)})" for k, v in
            sorted(by_kind.items(), key=lambda kv: -statistics.median(x["views"] for x in kv[1]))))
        for r in sorted(rs, key=lambda r: -r["views"]):
            bits = [f"{r['views']:,} views"]
            if r["watch"]:
                bits.append(f"avg watch {r['watch']}s")
            for k in ("saves", "shares", "clicks", "comments"):
                if r[k]:
                    bits.append(f"{r[k]} {k}")
            wd = datetime.date.fromisoformat(r["sent"]).strftime("%a")
            out.append(f"- {wd} {r['sent']} · {KIND.get(r['kind'], r['kind'])}: \"{r['hook']}\": " + ", ".join(bits))
        vids = [r for r in rs if r["watch"]]
        if vids and statistics.median(r["watch"] for r in vids) < 3:
            out.append(f"- Note: median average watch is {statistics.median(r['watch'] for r in vids)}s. People "
                       "swipe away in the first seconds, so the opening needs to hook harder: start on motion "
                       "or the question itself, with words on screen in the first second.")
    return "\n".join(out) + "\n"


def main():
    rows = collect()
    OUT.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()
    (OUT / f"{today}.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "latest.md").write_text(report(rows), encoding="utf-8")
    print(f"results: {len(rows)} sent post(s) in the last {DAYS} days -> social/_results/latest.md")


if __name__ == "__main__":
    main()
