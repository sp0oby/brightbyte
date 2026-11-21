"""Pip's Mail Club on autopilot: make next month's goodies, publish the pack, draft the letter.

    .venv\\Scripts\\python.exe tools\\monthly_club.py                 the full monthly job
    .venv\\Scripts\\python.exe tools\\monthly_club.py --month 2027-01 a specific month
    ... --skip-make   use a month that's already made (just publish + draft)
    ... --no-push     don't commit or push (no publishing)
    ... --no-draft    don't make the Resend draft

Windows Task Scheduler runs it on the 20th of each month (see SETUP.md). Steps:
  1. The agent team makes the month (book_team.py --goodies): letter, coloring page, activity sheet,
     email text, and the pack copy under website/club/. Skipped if that month's pack already exists.
  2. Commits ONLY that month's files (goodies/<month>/ and its website/club/ folder) and pushes, so
     Vercel publishes the pack. It never stages anything else you're working on.
  3. Waits until the pack link is live, then makes the letter as a DRAFT in Resend.
  4. Pops up a Windows notice. NOTHING IS EVER SENT: the owner reads the draft in Resend and presses Send.
Every step is logged to goodies/_automation.log and summed up in goodies/_automation.json (the Studio
shows it on the Mail Club card).
"""
import datetime
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
GOODIES = ROOT / "goodies"
PY = ROOT / ".venv" / "Scripts" / "python.exe"
LOG = GOODIES / "_automation.log"
STATUS = GOODIES / "_automation.json"


def log(msg):
    GOODIES.mkdir(exist_ok=True)
    line = f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    try:
        print(line, flush=True)
    except Exception:
        pass


def env_with_keys():
    env = os.environ.copy()
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"')
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def run(cmd, timeout=None, check=True):
    p = subprocess.run(cmd, cwd=str(ROOT), env=env_with_keys(), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    out = (p.stdout + p.stderr).strip()
    if check and p.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd[:3]))} failed ({p.returncode}): {out[-1500:]}")
    return out


def git(*args, check=True):
    return run(["git", *args], timeout=300, check=check)


def next_month():
    sys.path.insert(0, str(ROOT))
    import book_team  # noqa: E402  (same rule as the Studio: from the 10th on, next month)
    return book_team.default_month()


def notify(title, text):
    """Best-effort Windows toast. Falls back silently (the log and the Studio card still say it)."""
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
        "$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
        "$n = $t.GetElementsByTagName('text');"
        f"$n.Item(0).AppendChild($t.CreateTextNode({json.dumps(title)})) > $null;"
        f"$n.Item(1).AppendChild($t.CreateTextNode({json.dumps(text)})) > $null;"
        "$id = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe';"
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id).Show([Windows.UI.Notifications.ToastNotification]::new($t))"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=30,
                       capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as e:  # noqa: BLE001
        log(f"(could not show a Windows notice: {e})")


def save_status(**kw):
    kw["time"] = datetime.datetime.now().isoformat(timespec="seconds")
    STATUS.write_text(json.dumps(kw, indent=2), encoding="utf-8")


def site_url():
    try:
        return json.loads((ROOT / "brand" / "site.json").read_text(encoding="utf-8-sig")).get("url", "").rstrip("/")
    except (OSError, ValueError):
        return ""


def wait_live(url, minutes=12):
    deadline = time.time() + minutes * 60
    while time.time() < deadline:
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "brightbyte-studio/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(20)
    return False


def main(argv):
    # --scheduled = started by Windows (on the 20th, or at sign-in to catch up a missed 20th).
    # Between the 10th and the 19th there's nothing to catch up (the 20th hasn't come yet), so stay quiet.
    scheduled = "--scheduled" in argv
    if scheduled and "--month" not in argv and 10 <= datetime.date.today().day < 20:
        return
    month = argv[argv.index("--month") + 1] if "--month" in argv else next_month()
    skip_make, no_push, no_draft = "--skip-make" in argv, "--no-push" in argv, "--no-draft" in argv
    d = GOODIES / month
    g_done = d / "goodies.json"
    if scheduled and (d / "goodies_pack.pdf").exists() and g_done.exists() and \
            json.loads(g_done.read_text(encoding="utf-8-sig")).get("resend_broadcast_id"):
        return                                          # this month is already done: no log, no pop-up
    log(f"=== Pip's Mail Club: {month} ===")
    save_status(month=month, state="running", message="Making the goodies…")

    # 1. make the month (unless it's already made)
    if (d / "goodies_pack.pdf").exists() or skip_make:
        log("pack already made; skipping the agent run")
    else:
        log("starting the agent team (book_team.py --goodies)")
        run([str(PY), "book_team.py", "--goodies", "--month", month], timeout=3 * 3600, check=False)
    g_path = d / "goodies.json"
    if not (d / "goodies_pack.pdf").exists() or not g_path.exists():
        raise RuntimeError(f"the team didn't finish {month}'s pack; see the Mail Club card in the Studio")
    g = json.loads(g_path.read_text(encoding="utf-8-sig"))
    web = g.get("web_path", "")
    if not web:
        raise RuntimeError("goodies.json has no web_path (tools/make_goodies.py didn't finish)")
    web_dir = ROOT / "website" / pathlib.PurePosixPath(web.removeprefix("website/")).parent
    pack_url = f"{site_url()}/{web.removeprefix('website/').lstrip('/')}"
    log(f"pack ready: {pack_url}")

    # 2. publish: commit ONLY this month's files, then push (Vercel republishes on push)
    if no_push:
        log("--no-push: not committing or pushing")
    else:
        git("fetch", "-q", "origin")
        behind = git("rev-list", "--count", "HEAD..@{u}").strip()
        if behind != "0":
            git("pull", "--ff-only", "-q")
        paths = [str(d.relative_to(ROOT)), str(web_dir.relative_to(ROOT))]
        git("add", "--", *paths)
        if git("diff", "--cached", "--name-only", "--", *paths).strip():
            ym = datetime.date(*map(int, month.split("-")), 1)
            git("commit", "-q", "-m", f"Pip's Mail Club: {ym:%B %Y} pack", "--", *paths)
            log("committed this month's pack")
        ahead = git("rev-list", "--count", "@{u}..HEAD").strip()
        if ahead != "0":
            git("push", "-q")
            log(f"pushed {ahead} commit(s); Vercel is publishing")
        log("waiting for the pack to be online…")
        if not wait_live(pack_url):
            raise RuntimeError(f"the pack never came online at {pack_url}; check Vercel")
        log("pack is online")

    # 3. the Resend draft (never sends)
    if no_draft:
        log("--no-draft: not making the Resend draft")
        draft = ""
    elif g.get("resend_broadcast_id"):
        draft = g["resend_broadcast_id"]
        log(f"draft already exists: {draft}")
    else:
        out = run([str(PY), "tools/club_broadcast.py", str(d)], timeout=120)
        log(out)
        draft = json.loads(g_path.read_text(encoding="utf-8-sig")).get("resend_broadcast_id", "")

    ym = datetime.date(*map(int, month.split("-")), 1)
    msg = (f"{ym:%B}'s letter is a draft in Resend. Read it, send yourself a test, then press Send."
           if draft else f"{ym:%B}'s pack is ready. (No Resend draft was made.)")
    save_status(month=month, state="ready", message=msg, draft=draft,
                draft_url=f"https://resend.com/broadcasts/{draft}" if draft else "", pack_url=pack_url)
    log("done: " + msg)
    notify("Pip's letter is ready ✉", msg)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as e:  # noqa: BLE001
        log(f"STOPPED: {e}")
        try:
            month = sys.argv[sys.argv.index("--month") + 1] if "--month" in sys.argv else ""
        except Exception:  # noqa: BLE001
            month = ""
        save_status(month=month, state="stopped", message=f"The monthly Mail Club job stopped: {str(e)[:300]}")
        notify("Pip's Mail Club needs a look", str(e)[:200])
        sys.exit(1)
