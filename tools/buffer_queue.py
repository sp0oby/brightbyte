"""Queue one week of Brightbyte posts in Buffer (Instagram, TikTok, Pinterest), scheduled, never "now".

    python tools/buffer_queue.py social/2026-W48 <public base URL of the week's media> [--dry-run]

Reads   WEEK/week.json (captions), WEEK/out/manifest.json (files), brand/site.json "social"
        (time zone, post time, Pinterest boards, links) and .env BUFFER_API_KEY (never printed).
Writes  WEEK/buffer.json with every Buffer post id, so a week is never queued twice (the owner can
        edit or delete any post in Buffer before it goes out; deleting there is safe).
Buffer API: POST https://api.buffer.com (GraphQL), Authorization: Bearer <key>. Media must be public
HTTPS URLs, which is why tools/weekly_social.py publishes the week's files to the website first.
"""
import datetime
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.buffer.com"


def env_key():
    key = os.environ.get("BUFFER_API_KEY", "")
    f = ROOT / ".env"
    if not key and f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            if line.strip().startswith("BUFFER_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"')
    return key


def gql(key, query, variables=None):
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "brightbyte-studio/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Buffer said {e.code}: {e.read()[:300]!r}")
    if data.get("errors"):
        raise SystemExit(f"Buffer error: {data['errors'][0].get('message')}")
    return data["data"]


def channels(key):
    orgs = gql(key, "query { account { organizations { id name } } }")["account"]["organizations"]
    found = {}
    for org in orgs:
        q = """query { channels(input: { organizationId: %s }) {
                 id name displayName service isQueuePaused
                 metadata { ... on PinterestMetadata { boards { serviceId name } } } } }""" % json.dumps(org["id"])
        for ch in gql(key, q)["channels"]:
            found.setdefault(str(ch["service"]).lower(), ch)
    return found


CREATE = """mutation($input: CreatePostInput!) { createPost(input: $input) {
  ... on PostActionSuccess { post { id dueAt } }
  ... on MutationError { message } } }"""


def due(monday, day, cfg):
    tz = ZoneInfo(cfg.get("timezone", "America/New_York"))
    hh, mm = map(int, cfg.get("times", {}).get(day, cfg.get("post_time", "19:30")).split(":"))
    d = datetime.date.fromisoformat(monday) + datetime.timedelta(days=cfg.get("days", {}).get(day, 0))
    t = datetime.datetime(d.year, d.month, d.day, hh, mm, tzinfo=tz).astimezone(datetime.timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%S.000Z")


# A personal TikTok account gets no clickable bio link until 1,000 followers, so TikTok names the site
# in plain words. Change it in brand/site.json "social" -> "tiktok_cta" (e.g. "...link in bio." later).
TIKTOK_CTA = "Free printables at brightbytestudio.com."
NL = chr(10)


def split_tags(text):
    """('body', '#Tag #Tag') with the trailing hashtags pulled off the end (own line or same line)."""
    text = text.rstrip()
    head, _, last = text.rpartition(NL)
    if head and last.strip() and all(w.startswith("#") for w in last.split()):
        return head.rstrip(), last.strip()
    words = text.split(" ")
    i = len(words)
    while i > 0 and words[i - 1].startswith("#"):
        i -= 1
    return " ".join(words[:i]).rstrip(), " ".join(words[i:])


def with_tiktok_cta(text, cta=TIKTOK_CTA):
    """TikTok captions send people to the website, before the hashtags."""
    low = (text or "").lower()
    if not text or "brightbytestudio.com" in low:
        return text
    if "link in bio" in low:   # keep a caption's own wording, pointed where the CTA points
        if "link in bio" in cta.lower():
            return text
        return text.replace("link in bio", "brightbytestudio.com").replace("Link in bio", "brightbytestudio.com")
    body, tags = split_tags(text)
    return f"{body} {cta}" + (f" {tags}" if tags else "")


def amazon_books():
    """{slug: Amazon URL} for every book whose link the owner has filled in (website/assets/js/config.js)."""
    import re
    f = ROOT / "website" / "assets" / "js" / "config.js"
    text = f.read_text(encoding="utf-8") if f.exists() else ""
    block = re.search(r"amazon\s*:\s*\{(.*?)\}", text, re.S)
    return {k: v for k, v in re.findall(r'"([\w-]+)"\s*:\s*"([^"]*)"', block.group(1) if block else "") if v.strip()}


def book_title(slug):
    for d in sorted((ROOT / "books").glob(f"{slug}*")):
        try:
            return json.loads((d / "book.json").read_text(encoding="utf-8-sig"))["title"]
        except (OSError, KeyError, ValueError):
            continue
    return slug.replace("-", " ").title()


def with_book_line(text, title):
    """Swap the printables line for a book line (the bio link leads to the website's shelf and Amazon)."""
    line = f"Pip's book {title} is on Amazon: link in bio."
    if not text or title.lower() in text.lower():
        return text
    lines = text.split(NL)
    if any(l.startswith("Free printables") for l in lines):
        return NL.join(line if l.startswith("Free printables") else l for l in lines)
    body, tags = split_tags(text)
    return NL.join([body, line] + ([tags] if tags else []))


def plan(week, manifest, base, cfg, site_url):
    """Every post to make: (network, label, input-without-channel)."""
    jobs = []
    by_day = {m["day"]: m for m in manifest}
    books = amazon_books()
    title = book_title(next(iter(books))) if books else ""
    wk = int(week["week"].split("W")[-1])
    for n, post in enumerate(sorted(week["posts"], key=lambda p: cfg.get("days", {}).get(p["day"], 9))):
        m, cap, kind, day = by_day[post["day"]], dict(post.get("captions", {})), post["kind"], post["day"]
        cap["tiktok"] = with_tiktok_cta(cap.get("tiktok", ""), cfg.get("tiktok_cta", TIKTOK_CTA))
        # once a book is on Amazon, about every third Instagram caption mentions it (book-page posts already do)
        if title and kind != "book_page" and (wk * 4 + n) % 3 == 0:
            cap["instagram"] = with_book_line(cap.get("instagram", ""), title)
        f = m["files"]
        when = due(week["monday"], day, cfg)
        link = site_url + cfg.get("links", {}).get(kind, "/")
        url = lambda name: f"{base.rstrip('/')}/{name}"
        common = {"schedulingType": "automatic", "mode": "customScheduled", "dueAt": when}
        # Instagram: carousel (machine), single image (printable), reel (book page)
        if kind == "machine":
            ig_assets, ig_type = [{"image": {"url": url(n)}} for n in f["slides"]], "post"
        elif kind == "printable":
            ig_assets, ig_type = [{"image": {"url": url(f["image"])}}], "post"
        else:
            ig_assets, ig_type = [{"video": {"url": url(f["video"]), "metadata": {"thumbnailOffset": 1500}}}], "reel"
        jobs.append(("instagram", f"{day} Instagram {ig_type}", dict(common, text=cap.get("instagram", ""), assets=ig_assets,
                     metadata={"instagram": {"type": ig_type, "shouldShareToFeed": True, "isAiGenerated": True}})))
        if f.get("video") and cap.get("tiktok"):
            jobs.append(("tiktok", f"{day} TikTok video", dict(common, text=cap["tiktok"],
                         assets=[{"video": {"url": url(f["video"]), "metadata": {"thumbnailOffset": 1500}}}],
                         metadata={"tiktok": {"isAiGenerated": True}})))
        if f.get("pin"):
            jobs.append(("pinterest", f"{day} Pinterest pin", dict(common, text=cap.get("pinterest_description", ""),
                         assets=[{"image": {"url": url(f["pin"])}}],
                         metadata={"pinterest": {"title": cap.get("pinterest_title", "")[:100], "url": link,
                                                 "_board": cfg.get("pinterest_boards", {}).get(kind, "")}})))
    return jobs


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    wd = pathlib.Path(argv[0]); wd = wd if wd.is_absolute() else ROOT / wd
    base, dry = argv[1], "--dry-run" in argv
    week = json.loads((wd / "week.json").read_text(encoding="utf-8-sig"))
    manifest = json.loads((wd / "out" / "manifest.json").read_text(encoding="utf-8-sig"))
    site = json.loads((ROOT / "brand" / "site.json").read_text(encoding="utf-8-sig"))
    cfg = site.get("social", {})
    jobs = plan(week, manifest, base, cfg, site.get("url", "").rstrip("/"))
    if dry:
        for net, label, inp in jobs:
            print(f"{label:28s} {inp['dueAt']}  {len(inp['assets'])} asset(s)  {inp['text'][:60]!r}")
        return
    done_path = wd / "buffer.json"
    done = json.loads(done_path.read_text(encoding="utf-8")) if done_path.exists() else {}
    key = env_key()
    if not key:
        sys.exit("Put BUFFER_API_KEY=... in .env (Buffer → Settings → API).")
    chans = channels(key)
    made, skipped = 0, []
    for net, label, inp in jobs:
        if label in done:
            continue
        ch = chans.get(net)
        if not ch:
            skipped.append(f"{label} (no {net} channel connected in Buffer)")
            continue
        inp = json.loads(json.dumps(inp))
        if net == "pinterest":
            want = inp["metadata"]["pinterest"].pop("_board", "").lower()
            boards = (ch.get("metadata") or {}).get("boards") or []
            # Buffer lists only boards with at least one pin; brand/site.json keeps their public IDs as a fallback
            boards = boards or [{"name": n, "serviceId": i} for n, i in cfg.get("pinterest_board_ids", {}).items()
                                if not n.startswith("_")]
            board = next((b for b in boards if b["name"].lower() == want), boards[0] if boards else None)
            if not board:
                skipped.append(f"{label} (make a Pinterest board first)")
                continue
            inp["metadata"]["pinterest"]["boardServiceId"] = board["serviceId"]
        inp["channelId"] = ch["id"]
        res = gql(key, CREATE, {"input": inp})["createPost"]
        if res.get("message") and net == "instagram" and len(inp["assets"]) > 1:
            inp["assets"] = inp["assets"][:1]           # carousel not accepted: post the first slide
            res = gql(key, CREATE, {"input": inp})["createPost"]
        if res.get("message"):
            skipped.append(f"{label} (Buffer: {res['message']})")
            continue
        done[label] = res["post"]["id"]
        done_path.write_text(json.dumps(done, indent=2), encoding="utf-8")
        made += 1
        print(f"queued {label} for {inp['dueAt']}")
    print(f"{made} post(s) queued in Buffer; {len(done)} total this week.")
    for s in skipped:
        print("SKIPPED:", s)


if __name__ == "__main__":
    main(sys.argv[1:])
