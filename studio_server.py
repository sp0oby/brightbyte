"""
Brightbyte Studio — the local control center for the book team.

Start it:   .\run.ps1 studio      (or double-click "Brightbyte Studio.bat")
Then open:  http://127.0.0.1:8787

Only listens on this computer (127.0.0.1). It starts/stops book runs, streams their progress from
books/<id>/run_log.jsonl, serves page thumbnails, opens finished PDFs, and edits the idea inbox.
"""

import asyncio
import datetime
import json
import os
import pathlib
import re
import subprocess
import threading
import time

import uvicorn
from PIL import Image
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, JSONResponse
from starlette.routing import Route

ROOT = pathlib.Path(__file__).resolve().parent
BOOKS = ROOT / "books"
GOODIES = ROOT / "goodies"                       # Pip's Mail Club: one folder per month (YYYY-MM)
PY = ROOT / ".venv" / "Scripts" / "python.exe"
IDEAS = ROOT / "story-ideas.md"
UI = ROOT / "studio" / "studio.html"
HOST, PORT = "127.0.0.1", 8787

RUN = {"proc": None, "book": None, "product": None, "started": None, "out": [], "exit": None}
LOCK = threading.Lock()


# ---------------------------------------------------------------------------- helpers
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


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "book"


def safe_path(book, rel=""):
    p = (BOOKS / book / rel).resolve()
    if BOOKS.resolve() not in p.parents and p != BOOKS.resolve():
        raise PermissionError("outside the books folder")
    return p


def safe_goodies(month, rel=""):
    p = (GOODIES / month / rel).resolve()
    if GOODIES.resolve() not in p.parents:
        raise PermissionError("outside the goodies folder")
    return p


def target_from(params):
    """A file request names either a book (?book=) or a Mail Club month (?goodies=)."""
    if params.get("goodies"):
        return safe_goodies(params["goodies"], params.get("file", ""))
    return safe_path(params["book"], params.get("file", ""))


def month_options():
    t = datetime.date.today().replace(day=1)
    out = []
    for _ in range(3):
        out.append(t.strftime("%Y-%m"))
        t = (t + datetime.timedelta(days=32)).replace(day=1)
    return out


def goodies_summary(d):
    g = read_json(d / "goodies.json") or {}
    events = read_events(d)
    run = events[max((i for i, e in enumerate(events) if e.get("kind") == "start"), default=0):]
    costs = [float(m.group(1)) for e in events for m in [re.search(r"total cost \$([\d.]+)", e.get("msg", ""))] if m]
    pv = d / "preview"
    running = is_running(f"goodies:{d.name}")
    status = ("running" if running else "ready" if (d / "goodies_pack.pdf").exists()
              else "stopped" if events else "empty")
    email = (d / "email.md").read_text(encoding="utf-8-sig") if (d / "email.md").exists() else ""
    return {
        "id": d.name, "theme": g.get("theme", ""), "big_idea": g.get("big_idea", ""), "status": status,
        "previews": [{"file": f"preview/{p.name}", "mtime": int(p.stat().st_mtime)}
                     for p in sorted(pv.glob("pack_*.png"))] if pv.exists() else [],
        "pdfs": [n for n in ("goodies_pack.pdf", "coloring_page.pdf", "activity_sheet.pdf") if (d / n).exists()],
        "email": email, "web_path": g.get("web_path", ""),
        "resend_id": g.get("resend_broadcast_id", ""), "email_html": (d / "email.html").exists(),
        "cost": round(sum(costs), 2) if costs else None,
        "feed": [{"t": e.get("t"), "agent": e.get("agent"), "kind": e.get("kind"), "msg": e.get("msg", "")[:200]}
                 for e in run[-6:]],
    }


def read_json(p):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def read_events(d):
    f = d / "run_log.jsonl"
    if not f.exists():
        return []
    out = []
    for line in f.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def is_running(book=None):
    p = RUN["proc"]
    alive = p is not None and p.poll() is None
    return alive and (book is None or RUN["book"] == book)


def art_files(d):
    """Coloring pages live in pages/, picture-book illustrations in art/."""
    out = []
    for sub in ("pages", "art"):
        if (d / sub).exists():
            out += sorted((d / sub).glob("*.png"))
    return out


def summary(d):
    book = read_json(d / "book.json") or {}
    pages = art_files(d)
    pre = d / "preflight.md"
    pre_res = None
    if pre.exists():
        pre_res = "PASS" if "Result: PASS" in pre.read_text(encoding="utf-8-sig") else "FAIL"
    events = read_events(d)
    product, budget, stage = None, None, ""
    run_costs = []                          # one final cost per run (concepts + make add up)
    for e in events:
        if e.get("kind") == "start":
            product, budget, stage = e.get("product"), e.get("budget"), e.get("stage", "")
            run_costs.append(0.0)
        m = re.search(r"total cost \$([\d.]+)", e.get("msg", ""))
        if m:
            if not run_costs:
                run_costs.append(0.0)
            run_costs[-1] = float(m.group(1))   # repeated result lines overwrite, never add
    cost = round(sum(run_costs), 2) if any(run_costs) else None
    product = book.get("product") or product
    if is_running(d.name):
        status = "running"
    elif pre_res == "PASS":
        status = "ready"
    elif pre_res == "FAIL":
        status = "needs fixes"
    elif (d / "concepts.json").exists() and not book.get("spreads"):
        status = "pick a concept"
    elif pages:
        status = "stopped"
    else:
        status = "empty"
    title = book.get("title")
    if not title and (d / "concepts.json").exists():
        raw = read_json(d / "concepts.json")
        wt = raw.get("book", {}).get("working_title") if isinstance(raw, dict) else None
        title = f"{wt or 'New picture book'} (3 ideas)"
    return {
        "id": d.name, "title": title or d.name, "subtitle": book.get("subtitle", ""),
        "product": product or ("coloring" if pages else None), "stage": stage,
        "pages": len(pages), "status": status,
        "preflight": pre_res, "cost": cost, "budget": budget,
        "has_interior": (d / "interior.pdf").exists(), "has_cover": (d / "cover.pdf").exists(),
        "has_packet": (d / "kdp_packet.md").exists(), "mtime": d.stat().st_mtime,
    }


def marketing_kit(d):
    m = d / "marketing"
    if not m.exists():
        return None
    rel = lambda p: p.relative_to(d).as_posix()
    st = lambda p: int(p.stat().st_mtime)
    docs = []
    for p in sorted(m.glob("*.md")) + sorted((m / "aplus").glob("*.md")):
        docs.append({"name": p.stem.replace("_", " "), "text": p.read_text(encoding="utf-8-sig")})
    author = ROOT / "brand" / "marketing" / "author_central.md"
    if author.exists():
        docs.append({"name": "author central", "text": author.read_text(encoding="utf-8-sig")})
    return {
        "aplus": [{"file": rel(p), "mtime": st(p)} for p in sorted((m / "aplus").glob("*.png")) if "@2x" not in p.name],
        "videos": [{"file": rel(p), "mtime": st(p)} for p in sorted((m / "videos").glob("clip_*.mp4"))],
        "pdfs": [rel(p) for p in sorted(m.glob("*.pdf"))],
        "docs": docs,
    }


def concept_list(d):
    data = read_json(d / "concepts.json") or []
    if isinstance(data, dict):                    # tolerate {"concepts": [...], "recommendation": ...}
        rec = data.get("recommendation", "")
        data = data.get("concepts", [])
        for i, c in enumerate(data, 1):
            c["recommended"] = bool(rec) and rec.lower().startswith(f"concept {i}")
    return data if isinstance(data, list) else []


def cover_preview(d):
    """Picture of the FINISHED cover (back + spine + front), re-rendered whenever cover.pdf changes."""
    pdf = d / "cover.pdf"
    if not pdf.exists():
        return None
    png = d / "preview" / "cover.png"
    if not png.exists() or png.stat().st_mtime < pdf.stat().st_mtime:
        import pymupdf
        png.parent.mkdir(exist_ok=True)
        pymupdf.open(str(pdf))[0].get_pixmap(dpi=90).save(str(png))
    return {"file": "preview/cover.png", "mtime": int(png.stat().st_mtime)}


def parse_backlog(text, header_word):
    """Pull numbered backlog items like '1. **Title** — description' out of one section."""
    items, in_section = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            in_section = header_word.lower() in line.lower()
            continue
        if in_section:
            if line.startswith("**Starters") or line.strip() == "---":
                if items:
                    break
            m = re.match(r"^\d+\.\s+\*\*(.+?)\*\*\s*[—-]\s*(.*)$", line.strip())
            if m:
                desc = re.sub(r"`\[.*?\]`", "", m.group(2)).strip()
                items.append({"title": m.group(1).strip(), "desc": desc})
    return items


# ---------------------------------------------------------------------------- routes
async def index(request):
    return HTMLResponse(UI.read_text(encoding="utf-8"))


async def api_state(request):
    p = RUN["proc"]
    running = is_running()
    if p is not None and not running and RUN["exit"] is None:
        RUN["exit"] = p.poll()
    return JSONResponse({
        "running": running, "book": RUN["book"], "product": RUN["product"],
        "elapsed": int(time.time() - RUN["started"]) if (RUN["started"] and running) else 0,
        "exit": RUN["exit"], "out": RUN["out"][-25:],
    })


async def api_books(request):
    BOOKS.mkdir(exist_ok=True)
    books = [summary(d) for d in BOOKS.iterdir() if d.is_dir() and not d.name.startswith("_")]
    books.sort(key=lambda b: b["mtime"], reverse=True)
    return JSONResponse(books)


async def api_book(request):
    book_id = request.query_params["id"]
    since = int(request.query_params.get("since", 0))
    d = safe_path(book_id)
    if not d.exists():
        return JSONResponse({"error": "no such book"}, status_code=404)
    book = read_json(d / "book.json") or {}
    captions = {p.get("file"): p for p in book.get("pages", [])}
    captions.update({s.get("file"): {"caption": s.get("text", ""), "idea": s.get("scene", "")}
                     for s in book.get("spreads", []) if s.get("file")})
    images = []
    for f in art_files(d):
        rel = f"{f.parent.name}/{f.name}"
        meta = captions.get(rel, {})
        images.append({"file": rel, "mtime": int(f.stat().st_mtime), "caption": meta.get("caption", ""),
                       "idea": meta.get("idea", "")})
    cover = None
    if book.get("cover_art") and (d / book["cover_art"]).exists():
        cover = {"file": book["cover_art"], "mtime": int((d / book["cover_art"]).stat().st_mtime)}
    else:
        fc = next(iter(sorted((d / "cover").glob("*.png"))), None) if (d / "cover").exists() else None
        if fc:
            cover = {"file": f"cover/{fc.name}", "mtime": int(fc.stat().st_mtime)}
    events = read_events(d)
    text = lambda name: (d / name).read_text(encoding="utf-8-sig") if (d / name).exists() else ""
    return JSONResponse({
        "summary": summary(d), "book": book, "images": images, "cover": cover,
        "events": events[since:], "total_events": len(events),
        "preflight": text("preflight.md"), "packet": text("kdp_packet.md"), "concepts": text("concepts.md"),
        "concept_list": concept_list(d),
        "marketing": marketing_kit(d),
        "planned": len(book.get("spreads", [])) or None,
        "cover_final": cover_preview(d),
    })


async def api_goodies(request):
    GOODIES.mkdir(exist_ok=True)
    months = [goodies_summary(d) for d in GOODIES.iterdir() if d.is_dir() and not d.name.startswith("_")]
    months.sort(key=lambda m: m["id"], reverse=True)
    auto = read_json(GOODIES / "_automation.json")       # written by tools/monthly_club.py
    social = read_json(ROOT / "social" / "_automation.json")   # written by tools/weekly_social.py
    return JSONResponse({"months": months, "options": month_options(), "auto": auto, "social": social})


async def api_club_draft(request):
    """Make (or just preview) this month's letter as a DRAFT in Resend. Never sends."""
    body = await request.json()
    try:
        d = safe_goodies(str(body.get("month", "")))
    except PermissionError:
        return JSONResponse({"ok": False, "out": "unknown month"}, status_code=400)
    if not (d / "goodies.json").exists():
        return JSONResponse({"ok": False, "out": "this month has no goodies.json yet"}, status_code=400)
    cmd = [str(PY), "tools/club_broadcast.py", str(d)] + (["--preview"] if body.get("preview") else [])
    p = await asyncio.to_thread(subprocess.run, cmd, cwd=str(ROOT), capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=90)
    out = (p.stdout + p.stderr).strip()
    return JSONResponse({"ok": p.returncode == 0, "out": out})


def start(cmd, run_id, product):
    proc = subprocess.Popen(
        cmd, cwd=str(ROOT), env=env_with_keys(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace",
        creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
    )
    RUN.update(proc=proc, book=run_id, product=product, started=time.time(), out=[], exit=None)

    def pump():
        for line in proc.stdout:
            line = line.rstrip()
            if line:
                RUN["out"].append(line)
                del RUN["out"][:-300]
        RUN["exit"] = proc.wait()

    threading.Thread(target=pump, daemon=True).start()


async def api_run(request):
    body = await request.json()
    with LOCK:
        if is_running():
            return JSONResponse({"error": "The team is busy. Wait for it to finish or stop it first."},
                                status_code=409)
        if body.get("goodies"):                       # Pip's Mail Club month
            month = str(body.get("month") or "").strip()
            if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
                return JSONResponse({"error": "Pick a month."}, status_code=400)
            topic = (body.get("topic") or "").strip()[:300]
            start([str(PY), "book_team.py", "--goodies", "--month", month, "--topic", topic],
                  f"goodies:{month}", "goodies")
            return JSONResponse({"ok": True, "goodies": month})
        product = body.get("product", "coloring")
        if product not in ("coloring", "picture"):
            return JSONResponse({"error": "unknown product"}, status_code=400)
        pages = max(1, min(int(body.get("pages", 6)), 60))
        title = (body.get("title") or "Pip's Big Little World").strip()[:80]
        subtitle = (body.get("subtitle") or "A Coloring Book").strip()[:100]
        topic = (body.get("topic") or "").strip()[:300]
        concept = str(body.get("concept") or "").strip()
        revise = (body.get("revise") or "").strip()[:1500]
        existing = (body.get("book") or "").strip()
        if revise and not existing:
            return JSONResponse({"error": "Pick a book to revise."}, status_code=400)
        if existing:                                   # picture book: continue with the chosen concept
            if not safe_path(existing).exists():
                return JSONResponse({"error": "That book folder doesn't exist."}, status_code=404)
            book_id = existing
        else:
            base = title if product == "coloring" else (topic.split(" — ")[0] or "pip-story")
            book_id = f"{slug(base)}-{product}-{datetime.datetime.now().strftime('%m%d-%H%M')}"
        cmd = [str(PY), "book_team.py", product, str(pages), "--title", title, "--subtitle", subtitle,
               "--topic", topic, "--book", book_id]
        if concept:
            cmd += ["--concept", concept]
        if revise:
            cmd += ["--revise", revise]
        if body.get("market"):
            if not existing:
                return JSONResponse({"error": "Pick a finished book first."}, status_code=400)
            cmd += ["--market"]
        start(cmd, book_id, product)
    return JSONResponse({"ok": True, "book": book_id})


async def api_stop(request):
    p = RUN["proc"]
    if not is_running():
        return JSONResponse({"ok": True, "note": "nothing running"})
    # kill the whole tree (the team spawns Claude Code underneath)
    subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
    RUN["out"].append("Stopped from the Studio.")
    return JSONResponse({"ok": True})


async def api_open(request):
    body = await request.json()
    target = target_from(body)
    if not target.exists():
        return JSONResponse({"error": "file not found"}, status_code=404)
    os.startfile(str(target))   # opens in the default app on THIS computer (PDF viewer, Explorer)
    return JSONResponse({"ok": True})


async def thumb(request):
    qp = request.query_params
    rel = qp["file"]
    w = max(80, min(int(qp.get("w", 360)), 1800))
    src = target_from(qp)
    if not src.exists():
        return JSONResponse({"error": "missing"}, status_code=404)
    cache = target_from({**qp, "file": f".thumbs/{rel.replace('/', '_')}_{w}.jpg"})
    if not cache.exists() or cache.stat().st_mtime < src.stat().st_mtime:
        cache.parent.mkdir(exist_ok=True)
        im = Image.open(src).convert("RGB")
        im.thumbnail((w, w * 2), Image.LANCZOS)
        im.save(cache, quality=85)
    return FileResponse(str(cache), headers={"Cache-Control": "max-age=3600"})


async def raw_file(request):
    """Serve a book file as-is (videos for the marketing panel)."""
    src = target_from(request.query_params)
    if not src.exists() or src.suffix.lower() not in (".mp4", ".png", ".pdf", ".html"):
        return JSONResponse({"error": "missing"}, status_code=404)
    return FileResponse(str(src))


async def api_ideas(request):
    if request.method == "POST":
        body = await request.json()
        if "text" in body:
            if IDEAS.exists():
                (ROOT / "story-ideas.md.bak").write_text(IDEAS.read_text(encoding="utf-8-sig"), encoding="utf-8")
            IDEAS.write_text(body["text"], encoding="utf-8")
        elif body.get("add"):
            add_idea(body.get("kind", "coloring"), body["add"].strip(), body.get("desc", "").strip())
    text = IDEAS.read_text(encoding="utf-8-sig") if IDEAS.exists() else ""
    return JSONResponse({"text": text, "coloring": parse_backlog(text, "Coloring"),
                         "stories": parse_backlog(text, "Picture")})


def add_idea(kind, title, desc):
    lines = IDEAS.read_text(encoding="utf-8-sig").splitlines()
    word = "Coloring" if kind == "coloring" else "Picture"
    start = next(i for i, l in enumerate(lines) if l.startswith("## ") and word.lower() in l.lower())
    last_num, n = None, 0
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("## "):
            break
        m = re.match(r"^(\d+)\.\s", lines[i].strip())
        if m:
            if "your idea here" in lines[i] or "your topic here" in lines[i]:
                lines[i] = f"{m.group(1)}. **{title}** — {desc or 'new idea'} `[new]`"
                IDEAS.write_text("\n".join(lines) + "\n", encoding="utf-8")
                return
            last_num, n = i, int(m.group(1))
    if last_num is None:
        last_num = start + 1
    lines.insert(last_num + 1, f"{n + 1}. **{title}** — {desc or 'new idea'} `[new]`")
    IDEAS.write_text("\n".join(lines) + "\n", encoding="utf-8")


app = Starlette(routes=[
    Route("/", index),
    Route("/api/state", api_state),
    Route("/api/books", api_books),
    Route("/api/book", api_book),
    Route("/api/run", api_run, methods=["POST"]),
    Route("/api/stop", api_stop, methods=["POST"]),
    Route("/api/open", api_open, methods=["POST"]),
    Route("/api/ideas", api_ideas, methods=["GET", "POST"]),
    Route("/api/goodies", api_goodies),
    Route("/api/club-draft", api_club_draft, methods=["POST"]),
    Route("/thumb", thumb),
    Route("/file", raw_file),
])

if __name__ == "__main__":
    print(f"Brightbyte Studio running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")
