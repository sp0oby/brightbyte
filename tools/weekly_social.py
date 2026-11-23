"""Social autopilot: next week's Instagram, TikTok and Pinterest posts, queued in Buffer.

    .venv\\Scripts\\python.exe tools\\weekly_social.py              the full weekly job
    ... --skip-make     use the week that's already rendered
    ... --no-push       don't publish (no commit / push)
    ... --no-queue      don't send anything to Buffer

Windows Task Scheduler runs it every Saturday (see SETUP.md). Steps:
  0. Reads what's working in the niche (tools/trend_scan.py: YouTube outliers in kids' learning,
     read-alouds, kids' tech, teachers) and how our own posts did (tools/social_results.py: Buffer
     numbers); both go into the team's brief.
  1. The agent team plans and renders next week (book_team.py --social): 3 posts, 2 animated
     videos, a carousel, pins. Skipped if that week is already rendered. Then the Tuesday and
     Saturday posts are added: the next approved videos from the library (tools/library_episode.py).
  2. Copies the week's media to website/social/<week>-<random>/ and commits ONLY that folder and
     social/<week>/, then pushes so Vercel serves the files at public links (Buffer needs links).
  3. Waits until the media is online, then queues every post in Buffer at the set time.
  4. Pops up a Windows notice. Nothing posts until its scheduled time, and the owner can edit or
     delete anything in Buffer before then.
Log: social/_automation.log. Status (shown in the Studio): social/_automation.json.
"""
import datetime
import json
import pathlib
import secrets
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import monthly_club as mc  # noqa: E402  (shared helpers: run, git, notify, wait_live, site_url)

ROOT = mc.ROOT
SOCIAL = ROOT / "social"
LOG = SOCIAL / "_automation.log"
STATUS = SOCIAL / "_automation.json"


def log(msg):
    SOCIAL.mkdir(exist_ok=True)
    line = f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    try:
        print(line, flush=True)
    except Exception:
        pass


def save_status(**kw):
    kw["time"] = datetime.datetime.now().isoformat(timespec="seconds")
    STATUS.write_text(json.dumps(kw, indent=2), encoding="utf-8")


def main(argv):
    sys.path.insert(0, str(ROOT))
    import book_team  # noqa: E402
    week, monday = book_team.next_week()
    skip_make, no_push, no_queue = "--skip-make" in argv, "--no-push" in argv, "--no-queue" in argv
    wd = SOCIAL / week
    # --scheduled = started by Windows (Saturday 10:00, or at sign-in to catch up a missed Saturday).
    # If next week is already rendered and every post is in Buffer, there's nothing to do: stay quiet.
    if "--scheduled" in argv and (wd / "out" / "manifest.json").exists() and (wd / "buffer.json").exists():
        import buffer_queue as bq  # noqa: E402
        import library_episode  # noqa: E402
        library_episode.add(wd)
        site = json.loads((ROOT / "brand" / "site.json").read_text(encoding="utf-8-sig"))
        jobs = bq.plan(json.loads((wd / "week.json").read_text(encoding="utf-8-sig")),
                       json.loads((wd / "out" / "manifest.json").read_text(encoding="utf-8-sig")),
                       "https://x", site.get("social", {}), site.get("url", "").rstrip("/"))
        done = json.loads((wd / "buffer.json").read_text(encoding="utf-8"))
        if all(label in done for _, label, _ in jobs):
            return
    log(f"=== Social posts for {week} (Monday {monday}) ===")
    save_status(week=week, state="running", message="Planning and rendering next week's posts…")

    # 1. plan + render
    if (wd / "out" / "manifest.json").exists() or skip_make:
        log("week already rendered; skipping the agent run")
    else:
        # what's working in the niche, and how our own posts did: the team plans from both
        for tool in ("trend_scan.py", "social_results.py"):
            try:
                log((mc.run([str(mc.PY), f"tools/{tool}"], timeout=600).strip() or f"{tool} done").splitlines()[-1])
            except Exception as e:  # noqa: BLE001  (never stops the week)
                log(f"{tool} didn't finish ({str(e)[:150]}); planning without it")
        log("starting the agent team (book_team.py --social)")
        mc.run([str(mc.PY), "book_team.py", "--social"], timeout=2 * 3600, check=False)
    if not (wd / "out" / "manifest.json").exists():
        raise RuntimeError(f"the team didn't finish {week}; see social/{week}/run_log.jsonl")
    # 1b. the Tuesday and Saturday posts: next approved episodes from the video library (social/library/)
    import library_episode  # noqa: E402
    log(library_episode.add(wd))
    manifest = json.loads((wd / "out" / "manifest.json").read_text(encoding="utf-8"))

    # 2. publish the media on the website (Buffer fetches it from there)
    pub_file = wd / "published.json"
    pub = json.loads(pub_file.read_text(encoding="utf-8")) if pub_file.exists() else {}
    folder = pub.get("folder") or f"{week}-{secrets.token_hex(4)}"
    web_dir = ROOT / "website" / "social" / folder
    web_dir.mkdir(parents=True, exist_ok=True)
    names = []
    for m in manifest:
        for v in m["files"].values():
            names += v if isinstance(v, list) else [v]
    for n in names:
        shutil.copy2(wd / "out" / n, web_dir / n)
    base = f"{mc.site_url()}/social/{folder}"
    pub_file.write_text(json.dumps({"folder": folder, "base": base, "files": names}, indent=2), encoding="utf-8")
    log(f"media ready: {base} ({len(names)} files)")
    if no_push:
        log("--no-push: not committing or pushing")
    else:
        mc.git("fetch", "-q", "origin")
        if mc.git("rev-list", "--count", "HEAD..@{u}").strip() != "0":
            mc.git("pull", "--ff-only", "-q")
        paths = [str(web_dir.relative_to(ROOT)), str(wd.relative_to(ROOT))]
        if library_episode.LEDGER.exists():
            paths.append(str(library_episode.LEDGER.relative_to(ROOT)))
        mc.git("add", "--", *paths)
        if mc.git("diff", "--cached", "--name-only", "--", *paths).strip():
            mc.git("commit", "-q", "-m", f"Social posts for {week}", "--", *paths)
        if mc.git("rev-list", "--count", "@{u}..HEAD").strip() != "0":
            mc.git("push", "-q")
            log("pushed; Vercel is publishing")
        for n in names:   # every file: a re-run adds new ones (the Saturday episode) next to ones already live
            if not mc.wait_live(f"{base}/{n}"):
                raise RuntimeError(f"{n} never came online at {base}; check Vercel")
        log("media is online")

    # 3. queue in Buffer
    if no_queue:
        log("--no-queue: not sending anything to Buffer")
        out = "(not queued)"
    else:
        out = mc.run([str(mc.PY), "tools/buffer_queue.py", str(wd), base], timeout=600)
        log(out)
    skipped = [l for l in out.splitlines() if l.startswith("SKIPPED")]
    msg = (f"Next week's posts ({week}) are scheduled in Buffer. Look them over there; edit or delete "
           f"anything before it goes out." if not no_queue else f"{week} is rendered and published, not queued.")
    if skipped:
        msg += f" {len(skipped)} post(s) were skipped; see the log."
    save_status(week=week, state="ready", message=msg, base=base,
                hooks=[p.get("hook", "") for p in json.loads((wd / "week.json").read_text(encoding="utf-8-sig"))["posts"]])
    log("done: " + msg)
    mc.notify("Next week's posts are ready", msg[:200])


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as e:  # noqa: BLE001
        log(f"STOPPED: {e}")
        save_status(state="stopped", message=f"The social autopilot stopped: {str(e)[:300]}")
        mc.notify("Social autopilot needs a look", str(e)[:200])
        sys.exit(1)
