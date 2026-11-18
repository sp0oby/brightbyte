# Brightbyte — Setup, Publishing & Troubleshooting

## One-time setup (already done on this PC)
- Python 3.13, Node, Git: installed.
- `.venv` with everything in `requirements.txt`: installed. To reinstall:
  `.venv\Scripts\python.exe -m pip install -r requirements.txt`
- `.env` holds your Anthropic API key (`copy .env.example .env`, then paste the key). Never commit it
  or paste it into chat.
- Higgsfield: art uses the account you're signed into in the Claude app. No API key needed.

## Everyday
Double-click **`Brightbyte Studio.bat`** → http://127.0.0.1:8787. See `00-START-HERE.md`.

---

## Publishing a finished book on Amazon KDP (you do this part)
1. **Account:** kdp.amazon.com → sign in → Your Account: author/publisher info, **bank account**,
   **tax interview** (W-9 in the US). Required before you can publish.
2. **Create → Paperback.** In the Studio open the book → **KDP listing text** (copy button). It has
   every field: title, subtitle, series, description, 7 keywords, categories, reading ages, price.
3. **Details tab:** paste from the listing. **AI-generated content: Yes.** Images: AI-generated.
   Text: AI-generated. (The agents write and draw; both are reviewed by you.)
4. **Content tab:** free KDP ISBN. Then:
   - Coloring book: Black & white, white paper, **8.5 × 11**, **No bleed**.
   - Picture book: **Premium color**, white paper, **8.5 × 8.5**, **Bleed: Yes**.
   - Manuscript = `interior.pdf`. Cover = "Upload a cover you already have" → `cover.pdf`.
   - **Launch Previewer** and check every page.
5. **Pricing:** KDP shows print cost and royalty as you type.
6. **Order a proof copy** before publishing. Holding the real book catches what screens don't.
7. **Publish.** Amazon reviews it within about 72 hours.

---

## Website on Vercel (you do this part)
The website is the `website` folder. Vercel hosts it for free.

**First time (about 15 minutes):**
1. Open a terminal in `C:\Users\brand\OneDrive\Desktop\Brightbyte\website` and run `npx vercel login`.
   It opens your browser; sign in or create a free Vercel account there.
2. Run `npx vercel --prod`. Answer: set up and deploy **yes**, your account as the scope, link to an
   existing project **no**, project name **brightbyte-website**, directory **./** (the defaults are fine).
   It prints a web address like `brightbyte-website.vercel.app`. Open it and look.
3. In vercel.com → the project → **Settings → Domains**, add `brightbytestudio.com` and
   `www.brightbytestudio.com`. Vercel shows the exact DNS records to add; put them in at the company
   where you bought the domain. It can take from minutes to a few hours to go live.

**Every time something changes** (a new month of goodies, a new book, an Amazon link):
run `npx vercel --prod` in the `website` folder again.

## Pip's Mail Club on Kit (you do this part)
1. Create a free account at kit.com. Kit asks for a mailing address to print at the bottom of every
   email (US anti-spam law). A PO box works if you don't want to use your home address.
2. In Kit, make a **Form** (inline). Turn on the confirmation email (double opt-in). In the form's
   settings, say it's for grown-ups. Optional: set the confirmation email's download to this month's
   `goodies_pack.pdf`.
3. Find the form's number (in its embed code: `app.kit.com/forms/<number>/...`) and paste it into
   `website/assets/js/config.js` as `kitFormId: "<number>"`. Publish the website again.
4. Sign up yourself on the live site to test it.
5. **Each month:** Studio → Pip's Mail Club → **Make this month's goodies** → read the pack →
   publish the website → in Kit, **Broadcasts → New**, paste the subject, preview text and email from
   the Studio's **Email draft** → send yourself a test → send.

---

## Troubleshooting
| Problem | Fix |
|---|---|
| Run fails with a Higgsfield "authorization" error | Reconnect Higgsfield in the Claude app's connector settings, run again |
| Studio says "Studio server not running" | Double-click `Brightbyte Studio.bat` again |
| `.bat` window says the port is in use | The Studio is already running; just open http://127.0.0.1:8787 |
| "ANTHROPIC_API_KEY is missing" | Check `.env` has your real key on the `ANTHROPIC_API_KEY=` line |
| A book's preflight FAILs | Open it in the Studio, read the checklist, and use **Request changes** (e.g. "fix the preflight failures") |
| You'd rather use a Higgsfield API key | `tools/higgsfield_api_client.py` is a ready fallback; ask Claude to wire it in |
