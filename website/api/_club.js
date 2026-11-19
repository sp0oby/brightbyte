// Shared helpers for Pip's Mail Club (Resend). Files starting with "_" are not routes on Vercel.
//
// Settings come from Vercel → Project → Settings → Environment Variables (never from the code):
//   RESEND_API_KEY     a Resend API key with FULL access (contacts need it)
//   RESEND_SEGMENT_ID  the id of the "Pip's Mail Club" segment in Resend
//   CLUB_SECRET        any long random string; signs the confirm links
//   CLUB_FROM          optional, default: Pip at Brightbyte Books <pip@brightbytestudio.com>
//   SITE_URL           optional, default: https://brightbytestudio.com
//
// Double opt-in without a database: a new sign-up is saved in Resend as a contact that is still
// unsubscribed, and gets an email with a signed link. Tapping the link (api/confirm) flips the contact
// to subscribed. Broadcasts only reach subscribed contacts, so nobody gets letters they didn't confirm.
import crypto from "node:crypto";

const API = "https://api.resend.com";

export function config() {
  return {
    key: process.env.RESEND_API_KEY || "",
    segment: process.env.RESEND_SEGMENT_ID || "",
    secret: process.env.CLUB_SECRET || "",
    from: process.env.CLUB_FROM || "Pip at Brightbyte Books <pip@brightbytestudio.com>",
    site: (process.env.SITE_URL || "https://brightbytestudio.com").replace(/\/+$/, ""),
  };
}

export function ready(c) {
  return Boolean(c.key && c.segment && c.secret && c.secret.length >= 16);
}

export async function resend(c, method, path, body) {
  const r = await fetch(API + path, {
    method,
    headers: {
      Authorization: `Bearer ${c.key}`,
      "Content-Type": "application/json",
      "User-Agent": "brightbyte-mail-club/1.0",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = null;
  try { data = await r.json(); } catch { data = null; }
  return { ok: r.ok, status: r.status, data };
}

const b64url = (s) => Buffer.from(s, "utf8").toString("base64url");
export const unb64url = (s) => Buffer.from(String(s || ""), "base64url").toString("utf8");

function mac(c, email, exp) {
  return crypto.createHmac("sha256", c.secret).update(`${email.toLowerCase()}|${exp}`).digest("base64url");
}

export function confirmLink(c, email, days = 7) {
  const exp = Math.floor(Date.now() / 1000) + days * 86400;
  return `${c.site}/api/confirm/?e=${b64url(email)}&x=${exp}&t=${mac(c, email, exp)}`;
}

export function checkLink(c, e, x, t) {
  const email = unb64url(e);
  const exp = Number(x);
  if (!EMAIL.test(email) || !Number.isFinite(exp)) return { ok: false, why: "bad" };
  if (exp < Math.floor(Date.now() / 1000)) return { ok: false, why: "expired" };
  const want = Buffer.from(mac(c, email, exp));
  const got = Buffer.from(String(t || ""));
  if (want.length !== got.length || !crypto.timingSafeEqual(want, got)) return { ok: false, why: "bad" };
  return { ok: true, email };
}

export const EMAIL = /^[^\s@<>()",;:]{1,64}@[^\s@<>()",;:]{1,255}\.[A-Za-z]{2,24}$/;

export function confirmEmail(c, link) {
  const subject = "Pip's letters: tap to say yes";
  const text = [
    "Hello from Pip!",
    "",
    "Someone (we hope you!) asked to join Pip's Mail Club. Once a month I send grown-ups a new coloring page, an activity for the kitchen table, and one small AI idea to talk about at dinner.",
    "",
    "Tap this link to say yes:",
    link,
    "",
    "If this wasn't you, just ignore this email and you won't hear from us again.",
    "",
    "Your friend,",
    "Pip",
    "Brightbyte Books · " + c.site.replace(/^https?:\/\//, ""),
  ].join("\n");
  const html = `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"></head><body style="margin:0;background:#FFF6E6;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#FFF6E6;padding:24px 12px;">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#FFFFFF;border:2px solid #2B211A;border-radius:18px;">
<tr><td style="padding:28px 28px 8px;text-align:center;">
<img src="${c.site}/assets/email/pip-letter.png" width="110" alt="Pip holding a letter" style="display:block;margin:0 auto 12px;border:0;">
<h1 style="font-family:Georgia,'Times New Roman',serif;font-weight:normal;font-size:26px;line-height:1.25;color:#2B211A;margin:0 0 12px;">Hello from Pip!</h1>
</td></tr>
<tr><td style="padding:0 28px;font-family:'Trebuchet MS',Arial,sans-serif;font-size:16px;line-height:1.6;color:#2B211A;">
<p style="margin:0 0 14px;">Someone (we hope you!) asked to join <strong>Pip's Mail Club</strong>. Once a month I send grown-ups a new coloring page, an activity for the kitchen table, and one small AI idea to talk about at dinner.</p>
</td></tr>
<tr><td align="center" style="padding:10px 28px 22px;">
<a href="${link}" style="display:inline-block;background:#E2AE48;color:#2B211A;font-family:'Trebuchet MS',Arial,sans-serif;font-weight:bold;font-size:17px;text-decoration:none;padding:14px 26px;border-radius:999px;border:2px solid #2B211A;">Yes, send me Pip's letters</a>
</td></tr>
<tr><td style="padding:0 28px 26px;font-family:'Trebuchet MS',Arial,sans-serif;font-size:14px;line-height:1.5;color:#6B5B4B;">
<p style="margin:0 0 10px;">If this wasn't you, just ignore this email and you won't hear from us again.</p>
<p style="margin:0;">Your friend,<br>Pip</p>
</td></tr>
</table>
<p style="font-family:'Trebuchet MS',Arial,sans-serif;font-size:12px;color:#6B5B4B;margin:14px 0 0;">Brightbyte Books · <a href="${c.site}" style="color:#6B5B4B;">${c.site.replace(/^https?:\/\//, "")}</a></p>
</td></tr></table></body></html>`;
  return { subject, text, html };
}

export function json(res, status, body) {
  res.statusCode = status;
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  res.setHeader("Cache-Control", "no-store");
  res.end(JSON.stringify(body));
}
