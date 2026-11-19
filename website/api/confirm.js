// GET /api/confirm?e=..&x=..&t=..   (the link in the "tap to say yes" email)
// Checks the signed link, marks the contact subscribed in Resend, then shows the welcome page.
import { config, ready, resend, checkLink } from "./_club.js";

function go(res, path) {
  res.statusCode = 303;
  res.setHeader("Location", path);
  res.setHeader("Cache-Control", "no-store");
  res.end();
}

export default async function handler(req, res) {
  const c = config();
  if (!ready(c)) return go(res, "/link-expired/");
  const q = new URL(req.url, "https://x").searchParams;
  const v = checkLink(c, q.get("e"), q.get("x"), q.get("t"));
  if (!v.ok) return go(res, "/link-expired/");
  const r = await resend(c, "PATCH", `/contacts/${encodeURIComponent(v.email)}`, { unsubscribed: false });
  if (!r.ok) {
    console.error("resend confirm contact failed", r.status, r.data);
    return go(res, "/link-expired/?try=again");
  }
  return go(res, "/welcome/");
}
