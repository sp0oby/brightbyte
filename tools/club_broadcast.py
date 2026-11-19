"""Turn one month of Pip's Mail Club goodies into an email DRAFT in Resend. It never sends.

    python tools/club_broadcast.py goodies/2026-12            make the draft in Resend
    python tools/club_broadcast.py goodies/2026-12 --preview  only write goodies/2026-12/email.html

Reads   goodies/<month>/goodies.json (the email the team wrote), brand/site.json (url, from,
        reply-to, mailing address) and .env (RESEND_API_KEY, RESEND_SEGMENT_ID; never printed).
Writes  goodies/<month>/email.html (a preview of exactly what families will get), and in Resend a
        broadcast draft to the Mail Club segment. The owner opens Resend, reads it, and presses Send.
        The draft's id is saved in goodies.json ("resend_broadcast_id") so it's never made twice
        (pass --again to make a fresh one).
"""
import calendar
import html
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.resend.com"


def env():
    vals = {}
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("RESEND_API_KEY", "RESEND_SEGMENT_ID"):
        vals[k] = os.environ.get(k) or vals.get(k, "")
    return vals


def site():
    try:
        return json.loads((ROOT / "brand" / "site.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def call(key, method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "User-Agent": "brightbyte-studio/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


def is_live(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers={"User-Agent": "brightbyte-studio/1.0"}), timeout=15) as r:
            return r.status == 200
    except Exception:
        return False


LINK = re.compile(r"(https?://[^\s<]+[^\s<.,;:!?)\]'\"])")


def inline(text):
    out = html.escape(text, quote=False)
    return LINK.sub(r'<a href="\1" style="color:#3F8468;">\1</a>', out)


BULLET = re.compile(r"^\s*([-*•]|\d+[.)])\s+")


def body_html(body):
    """Paragraphs and simple lists (lines starting with -, * or 1.) to email-safe HTML."""
    parts = []
    for block in re.split(r"\n\s*\n", body.strip()):
        lines = [l.rstrip() for l in block.splitlines() if l.strip()]
        run, is_list = [], None
        for line in lines + [None]:                      # group consecutive list / text lines
            kind = None if line is None else bool(BULLET.match(line))
            if run and kind != is_list:
                if is_list:
                    items = "".join(f'<li style="margin:0 0 6px;">{inline(BULLET.sub("", l))}</li>' for l in run)
                    parts.append(f'<ul style="margin:0 0 16px;padding-left:22px;">{items}</ul>')
                else:
                    parts.append(f'<p style="margin:0 0 {6 if kind else 16}px;">{"<br>".join(inline(l) for l in run)}</p>')
                run = []
            if line is not None:
                run.append(line); is_list = kind
    return "\n".join(parts)


def build(g, s, pack_url):
    e = g.get("email", {})
    y, m = map(int, g["month"].split("-"))
    month = f"{calendar.month_name[m]} {y}"
    base = s.get("url", "").rstrip("/")
    body = e.get("body_md", "").replace("{{PACK_URL}}", pack_url)
    address = s.get("mailing_address", "").strip()
    pre = html.escape(e.get("preview_text", ""))
    page = f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{html.escape(e.get('subject', ''))}</title></head>
<body style="margin:0;background:#FFF6E6;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{pre}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#FFF6E6;padding:24px 12px;">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;">
<tr><td align="center" style="padding:4px 0 16px;"><a href="{base}"><img src="{base}/assets/email/logo.png" width="260" alt="Brightbyte Books" style="display:block;border:0;"></a></td></tr>
<tr><td style="background:#FFFFFF;border:2px solid #2B211A;border-radius:18px;padding:28px 28px 8px;font-family:'Trebuchet MS',Arial,sans-serif;font-size:16px;line-height:1.6;color:#2B211A;">
<p style="margin:0 0 6px;font-family:Arial,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#D9664A;font-weight:bold;">Pip's Mail Club · {month}</p>
<h1 style="font-family:Georgia,'Times New Roman',serif;font-weight:normal;font-size:28px;line-height:1.2;margin:0 0 18px;">{html.escape(g.get('theme', ''))}</h1>
{body_html(body)}
<table role="presentation" cellpadding="0" cellspacing="0" style="margin:6px 0 22px;"><tr><td style="background:#E2AE48;border:2px solid #2B211A;border-radius:999px;">
<a href="{pack_url}" style="display:inline-block;padding:13px 26px;font-family:'Trebuchet MS',Arial,sans-serif;font-weight:bold;font-size:17px;color:#2B211A;text-decoration:none;">Download this month's pack</a>
</td></tr></table>
<p style="margin:0 0 20px;font-size:14px;color:#6B5B4B;">This month's big idea: <strong style="color:#3F8468;">{html.escape(g.get('big_idea', ''))}</strong></p>
</td></tr>
<tr><td style="padding:18px 8px 0;font-family:Arial,sans-serif;font-size:12px;line-height:1.6;color:#6B5B4B;text-align:center;">
You're getting this because you joined Pip's Mail Club at <a href="{base}" style="color:#6B5B4B;">{s.get('display', base)}</a>.<br>
{html.escape(address)}<br>
<a href="{{{{{{RESEND_UNSUBSCRIBE_URL}}}}}}" style="color:#6B5B4B;">Unsubscribe</a>
</td></tr></table></td></tr></table></body></html>"""
    text = (f"PIP'S MAIL CLUB · {month.upper()}\n{g.get('theme', '')}\n\n{body.strip()}\n\n"
            f"Download this month's pack: {pack_url}\n\nThis month's big idea: {g.get('big_idea', '')}\n\n---\n"
            f"You're getting this because you joined Pip's Mail Club at {s.get('display', base)}.\n{address}\n"
            "Unsubscribe: {{{RESEND_UNSUBSCRIBE_URL}}}\n")
    return e.get("subject", ""), page, text, f"Pip's Mail Club · {month}"


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    d = (ROOT / argv[0]).resolve() if not pathlib.Path(argv[0]).is_absolute() else pathlib.Path(argv[0])
    preview, again = "--preview" in argv, "--again" in argv
    gp = d / "goodies.json"
    g = json.loads(gp.read_text(encoding="utf-8-sig"))
    s = site()
    if not g.get("web_path"):
        sys.exit("No web_path in goodies.json yet: run tools/make_goodies.py on this month first.")
    pack_url = s.get("url", "").rstrip("/") + "/" + g["web_path"].lstrip("/").removeprefix("website/")
    subject, page, text, name = build(g, s, pack_url)
    (d / "email.html").write_text(page, encoding="utf-8")
    print(f"preview written: {d / 'email.html'}")
    if preview:
        return

    problems = []
    if not s.get("mailing_address", "").strip():
        problems.append('brand/site.json needs "mailing_address" (US law: every marketing email shows one; a PO box is fine).')
    if not s.get("club_from"):
        problems.append('brand/site.json needs "club_from", e.g. "Pip at Brightbyte Books <pip@brightbytestudio.com>".')
    k = env()
    if not k["RESEND_API_KEY"] or not k["RESEND_SEGMENT_ID"]:
        problems.append("Put RESEND_API_KEY and RESEND_SEGMENT_ID in .env (see SETUP.md, Pip's Mail Club on Resend).")
    if g.get("resend_broadcast_id") and not again:
        problems.append(f"This month already has a Resend draft ({g['resend_broadcast_id']}). Pass --again to make a new one.")
    if problems:
        sys.exit("Not made:\n- " + "\n- ".join(problems))
    if not is_live(pack_url):
        print(f"WARNING: the pack isn't online yet ({pack_url}). Save a version and push before you press Send.")

    payload = {"segment_id": k["RESEND_SEGMENT_ID"], "from": s["club_from"], "subject": subject,
               "html": page, "text": text, "name": name}
    if s.get("club_reply_to"):
        payload["reply_to"] = s["club_reply_to"]
    status, data = call(k["RESEND_API_KEY"], "POST", "/broadcasts", payload)
    if status >= 300 or not data.get("id"):
        sys.exit(f"Resend said no ({status}): {data.get('message') or data}")
    g["resend_broadcast_id"] = data["id"]
    gp.write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"draft made in Resend: {name}  ->  https://resend.com/broadcasts/{data['id']}")
    print("Nothing was sent. Open it in Resend, send yourself a test, then press Send.")


if __name__ == "__main__":
    main(sys.argv[1:])
