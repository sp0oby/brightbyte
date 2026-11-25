"""A one-off letter to Pip's Mail Club (a book launch, news) as an email DRAFT in Resend. Never sends.

    python tools/club_letter.py letters/2026-11-remi-launch            make the draft in Resend
    python tools/club_letter.py letters/2026-11-remi-launch --preview  only write email.html

Reads   LETTER/letter.json: name (Resend's label), subject, preview_text, kicker, title, body_md,
        button_text + button_url (optional), note (optional small line under the button).
Uses the monthly letter's look, footer, mailing address and unsubscribe link (tools/club_broadcast.py),
and the same segment. Writes LETTER/email.html (exactly what families get) and saves the draft id
in letter.json so a letter is never drafted twice (--again makes a fresh one). The owner opens the
draft in Resend, sends a test, then presses Send.
"""
import html
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import club_broadcast as cb  # noqa: E402  (env, site, call, is_live, body_html, inline)


def build(L, s):
    base = s.get("url", "").rstrip("/")
    address = s.get("mailing_address", "").strip()
    btn = ""
    if L.get("button_url"):
        btn = (f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:6px 0 14px;"><tr>'
               f'<td style="background:#E2AE48;border:2px solid #2B211A;border-radius:999px;">'
               f'<a href="{html.escape(L["button_url"])}" style="display:inline-block;padding:13px 26px;'
               f"font-family:'Trebuchet MS',Arial,sans-serif;font-weight:bold;font-size:17px;color:#2B211A;"
               f'text-decoration:none;">{html.escape(L.get("button_text", "Open"))}</a></td></tr></table>')
    note = (f'<p style="margin:0 0 20px;font-size:14px;color:#6B5B4B;">{cb.inline(L["note"])}</p>'
            if L.get("note") else '<div style="height:8px"></div>')
    page = f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{html.escape(L['subject'])}</title></head>
<body style="margin:0;background:#FFF6E6;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{html.escape(L.get('preview_text', ''))}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#FFF6E6;padding:24px 12px;">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;">
<tr><td align="center" style="padding:4px 0 16px;"><a href="{base}"><img src="{base}/assets/email/logo.png" width="260" alt="Brightbyte Books" style="display:block;border:0;"></a></td></tr>
<tr><td style="background:#FFFFFF;border:2px solid #2B211A;border-radius:18px;padding:28px 28px 8px;font-family:'Trebuchet MS',Arial,sans-serif;font-size:16px;line-height:1.6;color:#2B211A;">
<p style="margin:0 0 6px;font-family:Arial,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#D9664A;font-weight:bold;">{html.escape(L.get('kicker', "Pip's Mail Club"))}</p>
<h1 style="font-family:Georgia,'Times New Roman',serif;font-weight:normal;font-size:28px;line-height:1.2;margin:0 0 18px;">{html.escape(L.get('title', ''))}</h1>
{cb.body_html(L['body_md'])}
{btn}{note}
{cb.body_html(L.get('after_md', ''))}
</td></tr>
<tr><td style="padding:18px 8px 0;font-family:Arial,sans-serif;font-size:12px;line-height:1.6;color:#6B5B4B;text-align:center;">
You're getting this because you joined Pip's Mail Club at <a href="{base}" style="color:#6B5B4B;">{s.get('display', base)}</a>.<br>
{html.escape(address)}<br>
<a href="{{{{{{RESEND_UNSUBSCRIBE_URL}}}}}}" style="color:#6B5B4B;">Unsubscribe</a>
</td></tr></table></td></tr></table></body></html>"""
    text = (f"{L.get('kicker', '').upper()}\n{L.get('title', '')}\n\n{L['body_md'].strip()}\n\n"
            + (f"{L.get('button_text', '')}: {L['button_url']}\n" if L.get("button_url") else "")
            + (f"{L['note']}\n" if L.get("note") else "")
            + f"\n---\nYou're getting this because you joined Pip's Mail Club at {s.get('display', base)}.\n{address}\n"
            "Unsubscribe: {{{RESEND_UNSUBSCRIBE_URL}}}\n")
    return page, text


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    d = pathlib.Path(argv[0])
    d = d if d.is_absolute() else cb.ROOT / d
    lp = d / "letter.json"
    L = json.loads(lp.read_text(encoding="utf-8-sig"))
    s = cb.site()
    page, text = build(L, s)
    (d / "email.html").write_text(page, encoding="utf-8")
    print(f"preview written: {d / 'email.html'}")
    if "--preview" in argv:
        return
    k = cb.env()
    problems = []
    if not s.get("mailing_address", "").strip() or not s.get("club_from"):
        problems.append('brand/site.json needs "mailing_address" and "club_from".')
    if not k["RESEND_API_KEY"] or not k["RESEND_SEGMENT_ID"]:
        problems.append("Put RESEND_API_KEY and RESEND_SEGMENT_ID in .env.")
    if L.get("resend_broadcast_id") and "--again" not in argv:
        problems.append(f"This letter already has a Resend draft ({L['resend_broadcast_id']}). Pass --again for a new one.")
    if problems:
        sys.exit("Not made:\n- " + "\n- ".join(problems))
    if L.get("button_url") and not cb.is_live(L["button_url"]):
        print(f"note: couldn't confirm {L['button_url']} from here (Amazon often refuses scripts); open it yourself.")
    payload = {"segment_id": k["RESEND_SEGMENT_ID"], "from": s["club_from"], "subject": L["subject"],
               "html": page, "text": text, "name": L.get("name", L["subject"])}
    if s.get("club_reply_to"):
        payload["reply_to"] = s["club_reply_to"]
    status, data = cb.call(k["RESEND_API_KEY"], "POST", "/broadcasts", payload)
    if status >= 300 or not data.get("id"):
        sys.exit(f"Resend said no ({status}): {data.get('message') or data}")
    L["resend_broadcast_id"] = data["id"]
    lp.write_text(json.dumps(L, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"draft made in Resend: {payload['name']}  ->  https://resend.com/broadcasts/{data['id']}")
    print("Nothing was sent. Open it in Resend, send yourself a test, then press Send.")


if __name__ == "__main__":
    main(sys.argv[1:])
