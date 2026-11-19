// POST /api/subscribe  {email, grown_up, website}
// Saves the sign-up in Resend as a not-yet-confirmed contact and emails a confirm link (double opt-in).
import { config, ready, resend, confirmLink, confirmEmail, EMAIL, json } from "./_club.js";

async function readBody(req) {
  if (req.body && typeof req.body === "object") return req.body;
  const raw = typeof req.body === "string" ? req.body : await new Promise((ok) => {
    let s = ""; req.on("data", (d) => { s += d; if (s.length > 10000) req.destroy(); }); req.on("end", () => ok(s));
  });
  try { return JSON.parse(raw); } catch { return Object.fromEntries(new URLSearchParams(raw)); }
}

export default async function handler(req, res) {
  if (req.method !== "POST") { res.setHeader("Allow", "POST"); return json(res, 405, { ok: false }); }
  const c = config();
  if (!ready(c)) return json(res, 503, { ok: false, code: "not_open" });

  const b = await readBody(req);
  const email = String(b.email || b.email_address || "").trim();
  if (b.website) return json(res, 200, { ok: true });          // honeypot filled in: a bot. Say nothing.
  if (!EMAIL.test(email)) return json(res, 400, { ok: false, code: "email" });
  const grownUp = b.grown_up === true || b.grown_up === "on" || b.grown_up === "true";
  if (!grownUp) return json(res, 400, { ok: false, code: "grown_up" });

  // Already on the list?
  const found = await resend(c, "GET", `/contacts/${encodeURIComponent(email)}`);
  if (found.ok && found.data) {
    if (found.data.unsubscribed === false) return json(res, 200, { ok: true, code: "already" });
    // Signed up very recently and hasn't confirmed yet: don't send a second email (stops mail bombing)
    const made = Date.parse(found.data.created_at || "");
    if (Number.isFinite(made) && Date.now() - made < 10 * 60 * 1000) return json(res, 200, { ok: true, code: "sent" });
  } else {
    // (No "properties": Resend rejects any property not created in its dashboard first.)
    const made = await resend(c, "POST", "/contacts", { email, unsubscribed: true, segments: [{ id: c.segment }] });
    const exists = made.status === 409 || /already exist/i.test(String(made.data && made.data.message));
    if (!made.ok && !exists) {
      console.error("resend create contact failed", made.status, made.data);
      return json(res, 502, { ok: false, code: "later" });   // nothing saved, so no confirm email either
    }
  }

  const mail = confirmEmail(c, confirmLink(c, email));
  const sent = await resend(c, "POST", "/emails", { from: c.from, to: [email], subject: mail.subject, html: mail.html, text: mail.text });
  if (!sent.ok) {
    console.error("resend confirm email failed", sent.status, sent.data);
    return json(res, 502, { ok: false, code: "later" });
  }
  return json(res, 200, { ok: true, code: "sent" });
}
