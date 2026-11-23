"""Add next week's library episodes (the "tue" and "sat" slots: Tuesday and Sunday) to a rendered week.

    python tools/library_episode.py social/2026-W48

The 19 finished episodes in social/library/out/ (approved by the owner on 2026-11-19) go out twice a
week, Tuesdays and Saturdays (DAYS), on Instagram (reel), TikTok and Pinterest. tools/weekly_social.py calls this after
the agent team renders Mon/Wed/Fri, before the week's media is published, so nothing else changes.

Order: "Meet Pip" and "Meet Remi" first (new followers meet the characters), then the rest in
library order, skipping an episode that repeats the week's Monday machine (it waits a week).
Ledger: social/library/schedule.json {"2026-W48 sat": "13-meet-pip", ...}; one episode per day slot,
and no episode is used twice. When all 19 are used it prints a note and adds nothing.
"""
import json
import pathlib
import shutil
import sys

from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import make_social_week as sw  # noqa: E402  (brand fonts, colors, text blocks)

ROOT = sw.ROOT
LIB = ROOT / "social" / "library"
LEDGER = LIB / "schedule.json"
DAYS = ["tue", "sat"]          # also in brand/site.json "social" -> "days"
FIRST = ["13-meet-pip", "14-meet-remi"]
# a week's Monday machine -> words that mark an episode about the same machine
SAME = {"speaker": ["speaker", "misheard"], "robot_vacuum": ["robot-vacuum"], "tablet": ["tablet", "video-suggestions"],
        "router": ["router"], "bird_window": []}


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write(p, data):
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def pick(episodes, ledger, week):
    used = set(ledger.values())
    order = [e for i in FIRST for e in episodes if e["id"] == i] + [e for e in episodes if e["id"] not in FIRST]
    machine = next((p.get("machine", "") for p in week["posts"] if p.get("kind") == "machine"), "")
    avoid = SAME.get(machine, [])
    fresh = [e for e in order if e["id"] not in used]
    return next((e for e in fresh if not any(w in e["id"] for w in avoid)), fresh[0] if fresh else None)


def make_pin(ep, index, out_path):
    """1000x1500 Pinterest pin: the episode's middle painted frame, the hook on top, the web address below."""
    frame = LIB / "frames" / f"{index * 3 + 1:02d}.png"
    if not frame.exists():
        frame = LIB / "frames" / f"{index * 3:02d}.png"
    img = Image.open(frame).convert("RGB")
    w, h = img.size                                   # 9:16 -> crop 4:5 from the middle
    ch = int(w * 5 / 4)
    top = max(0, (h - ch) // 2)
    art = img.crop((0, top, w, top + ch)).resize((1000, 1250), Image.LANCZOS)
    pin = Image.new("RGBA", (1000, 1500), sw.CREAM + (255,))
    pin.paste(art, (0, 250))
    hook = sw.text_block(ep["hook"], sw.font("story", 58), 920, sw.INK, max_lines=3)
    pin.alpha_composite(hook, ((1000 - hook.width) // 2, max(20, (250 - hook.height) // 2)))
    pin.convert("RGB").save(out_path, quality=88, optimize=True)


def pinterest_text(ep):
    lines = " ".join(s["line"] for s in ep["shots"] if s.get("line"))
    tail = "A plain answer for kids 3 to 7" if ep["hook"].endswith("?") else "A Pip and Remi video for kids 3 to 7"
    title = f"{ep['hook']} {tail}"
    desc = (f"{lines} The big idea: {ep['big_idea']} A short Pip and Remi video for ages 3 to 7. "
            f"Free printables at {sw.SITE}/free.")
    return title[:100], desc[:500]


def add_day(wd, day, episodes, ledger):
    week_file, man_file = wd / "week.json", wd / "out" / "manifest.json"
    week, manifest = read(week_file), read(man_file)
    if any(p.get("day") == day for p in week["posts"]) and any(m.get("day") == day for m in manifest):
        return f"{week['week']} already has its {day} episode"
    slot = f"{week['week']} {day}"
    chosen = ledger.get(slot)
    ep = next((e for e in episodes if e["id"] == chosen), None) if chosen else pick(episodes, ledger, week)
    if not ep:
        return f"all library episodes have been posted; no {day} episode this week (make more!)"
    src = LIB / "out" / f"{ep['id']}.mp4"
    if not src.exists():
        raise SystemExit(f"missing {src}; rebuild it with tools/make_episode.py {ep['id']}")
    out = wd / "out"
    shutil.copy2(src, out / f"{day}_video.mp4")
    make_pin(ep, episodes.index(ep), out / f"{day}_pin.jpg")
    title, desc = pinterest_text(ep)
    week["posts"] = [p for p in week["posts"] if p.get("day") != day] + [{
        "day": day, "kind": "episode", "episode": ep["id"], "hook": ep["hook"],
        "captions": dict(ep["captions"], pinterest_title=title, pinterest_description=desc)}]
    manifest = [m for m in manifest if m.get("day") != day] + [{
        "day": day, "kind": "episode", "files": {"video": f"{day}_video.mp4", "pin": f"{day}_pin.jpg"},
        "episode": ep["id"]}]
    write(week_file, week)
    write(man_file, manifest)
    ledger[slot] = ep["id"]
    write(LEDGER, dict(sorted(ledger.items())))
    left = len(episodes) - len(set(ledger.values()))
    return f"{slot}: episode {ep['id']} ({left} left in the library)"


def add(week_dir):
    wd = pathlib.Path(week_dir)
    wd = wd if wd.is_absolute() else ROOT / wd
    episodes = read(LIB / "episodes.json")["episodes"]
    ledger = read(LEDGER) if LEDGER.exists() else {}
    for k in [k for k in ledger if " " not in k]:      # old one-a-week ledger: "2026-W48" was the Saturday
        ledger[f"{k} sat"] = ledger.pop(k)
    return chr(10).join(add_day(wd, day, episodes, ledger) for day in DAYS)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print(add(sys.argv[1]))
