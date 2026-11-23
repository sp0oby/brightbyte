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
   **Brand rules, same on every book forever:** author **Brightbyte Books**, series **Pip and Remi**
   (Amazon builds the series page from this exact text), reading age **3 to 7**, 3 categories.
4. **Content tab:** free KDP ISBN (Amazon then shows "Independently published" as the publisher;
   that's expected). Then:
   - Coloring book: Black & white, white paper, **8.5 × 11**, **No bleed**.
   - Picture book: **Premium color**, white paper, **8.5 × 8.5**, **Bleed: Yes**.
   - Manuscript = `interior.pdf`. Cover = "Upload a cover you already have" → `cover.pdf`.
   - **Launch Previewer** and check every page.
5. **Pricing:** KDP shows print cost and royalty as you type.
6. **Order a proof copy** before publishing. Holding the real book catches what screens don't.
7. **Publish.** Amazon reviews it within about 72 hours.
8. **Kindle eBook** (picture books, after the paperback is live):
   `.venv\Scripts\python.exe tools\build_ebook.py books\<book>` makes `ebook/ebook.pdf` and `ebook/cover.jpg`; then follow the
   "Kindle eBook" section of the book's listing packet (Amazon's free Kindle Create, $3.99, 70%).
9. **Everything after launch** (author page, A+ Content, reviews, social, ads, the monthly rhythm):
   the launch playbook, `docs/launch-playbook.html` (also published as a page you can tick off).

---

## Website on Vercel (you do this part)
The website is the `website` folder. The project lives in the private GitHub repo
`sp0oby/brightbyte`, and Vercel publishes the site from it for free, by itself, every time a new
version is pushed.

**First time (about 15 minutes):**
1. Go to vercel.com and choose **Sign up → Continue with GitHub** (the free Hobby plan is fine).
2. **Add New… → Project → Import** the `brightbyte` repo. Vercel asks for permission to see it:
   allow just that one repo.
3. Before clicking Deploy, set **Root Directory** to `website` (click Edit next to it).
   Framework preset: **Other**. Leave the build command empty. Click **Deploy**.
   You get an address like `brightbyte-xxxx.vercel.app`. Open it and look.
4. Project → **Settings → Domains**: add `brightbytestudio.com`, and let Vercel add
   `www.brightbytestudio.com` too. Vercel shows the exact DNS records; enter them at the company
   where you bought the domain. It goes live in minutes to a few hours.

**Every time something changes** (a new month of goodies, a new book, an Amazon link):
save a version and push it (`git push`, or ask Claude to "save a version and push"). Vercel
republishes by itself in about a minute.

## Pip's Mail Club on Resend (you do this part)
The sign-up box is on our website. Behind it, Resend keeps the list and sends the letters.
Free for up to 1,000 families on the list (then $40/month up to 5,000). Menu names may differ
slightly as Resend updates its site. Never paste keys into chat; they go only where these steps say.

**1. Account (5 min).** Sign up free at resend.com.

**2. Your domain (10 min + waiting).** Resend → **Domains → Add domain** → `brightbytestudio.com`.
   Resend shows a few DNS records (MX, SPF/TXT, DKIM). Add them where you bought the domain, like the
   Vercel ones, then click **Verify**. This is what keeps Pip's letters out of spam.

**3. The club list.** Resend → **Audience / Contacts → Segments → Create segment**, name it
   `Pip's Mail Club`. Copy its **ID** (in the segment's page or URL).

**4. A key.** Resend → **API Keys → Create API key**, name `brightbyte`, permission
   **Full access** (adding contacts needs it). It's shown once: keep the tab open for step 5 and 6.

**5. Tell the website (Vercel).** vercel.com → the project → **Settings → Environment Variables**,
   add these three (all environments), then **Deployments → ⋯ → Redeploy**:
   - `RESEND_API_KEY` = the key from step 4
   - `RESEND_SEGMENT_ID` = the ID from step 3
   - `CLUB_SECRET` = a long random string that signs the "tap to say yes" links. Make one in
     PowerShell (it prints only on your screen):
     `[guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')`

**6. Tell the Studio.** Open `.env` in Notepad and add the same two lines as in `.env.example`:
   `RESEND_API_KEY=...` and `RESEND_SEGMENT_ID=...` (the Studio makes each month's draft with them).

**7. Your details** in `brand/site.json`:
   - `mailing_address`: required by US law on every letter. A PO box or virtual mailbox is fine.
   - `club_from`: already `Pip at Brightbyte Books <pip@brightbytestudio.com>`.
   - `club_reply_to` (optional): where parents' replies go. To have a real `pip@brightbytestudio.com`
     inbox, set up email forwarding where you bought the domain, to your own email.

**8. Test it.** On the live site, sign up with your own email and tick the grown-up box. Pip's
   "tap to say yes" email arrives; tap it and you land on the welcome page. In Resend → Contacts you
   now show as subscribed. (If you never tap it, you stay unsubscribed and never get letters.)

**9. Each month: autopilot.** Windows runs **Brightbyte Mail Club** (Task Scheduler) on the 20th at
   10:00. It makes next month's pack, publishes it (commits only that month's files and pushes), waits
   until the pack link is live, and puts the letter in Resend as a **draft**. A Windows notice says
   "Pip's letter is ready". **You:** open the draft in Resend (the Studio's Mail Club card links to it),
   send yourself a test, then press **Send** or schedule it for the 1st. The team never sends.
   - Your computer must be on and you signed in. If it was off, or nobody was signed in on the 20th, it
     catches up 3 minutes after you next sign in (from the 20th to the 9th; it stays quiet otherwise).
   - Log: `goodies\_automation.log`. Status shows on the Studio's Mail Club card.
   - Run it now by hand: Task Scheduler → **Brightbyte Mail Club** → Run, or
     `.venv\Scripts\python.exe tools\monthly_club.py`
   - Turn it off: Task Scheduler → **Brightbyte Mail Club** → Disable.
   - The Studio button **Make this month's goodies** still works for an extra or redo month; then use
     **✉ Email draft → Make the draft in Resend** yourself.

## Social autopilot on Buffer (you do this part, once, about 30 minutes)
Every Saturday at 10:00 Windows runs **Brightbyte Social Posts** (missed it because the PC was off or
nobody was signed in? It catches up 3 minutes after the next sign-in, and stays quiet when next week
is already in Buffer): the team plans next week's three
posts, renders two animated videos plus a carousel and pins from art we own (no Higgsfield credits,
about $2 to $3 of AI time), publishes the media on the website, and schedules 8 posts in Buffer at
Eastern time: Mon 7 pm, Tue 7 pm (library video), Wed noon, Thu 9 am (from the book), Sun 9 pm (library
video); times and days live in `brand/site.json` → `"social"` (from Buffer's 2026 timing study). Nothing goes out before its time, and you can edit or delete any
post in Buffer first.

1. **Make the accounts, all named @brightbytebooks** (pictures and bios: `brand/social/README.md`):
   - **Instagram** → Settings → Account type → switch to **Professional** (Creator or Business).
     Then turn on **Share to Threads** so posts also appear on Threads.
   - **TikTok**: a normal account is fine.
   - **Pinterest**: a free **Business** account, with the four boards named exactly:
     *AI for kids, explained simply* · *Free AI printables for kids* · *Pip and Remi books* ·
     *Classroom activities about AI* (covers in `brand/social/`). Pin each cover to its board
     first: Buffer only sees boards that have at least one pin.
2. **Buffer** (free plan, 3 channels): sign up at buffer.com, connect Instagram (Professional,
   sign in with Instagram; no Facebook needed), TikTok (choose **automatic publishing**) and
   Pinterest.
3. **The key**: Buffer → **Settings → API** → create a personal key. Open `.env` in Notepad and
   paste it after `BUFFER_API_KEY=`. Don't paste it in chat.
4. **Test**: Task Scheduler → **Brightbyte Social Posts** → **Run**, or
   `.venv\Scripts\python.exe tools\weekly_social.py`. When the Windows notice appears, open Buffer:
   next week's posts are in the queue.

- Before planning, it reads what's working in the niche (`social\_trends\latest.md`: YouTube videos in
  kids' learning, read-alouds, kids' tech and teaching that beat their channel's usual) and how our own
  posts did (`social\_results\latest.md`: Buffer views, watch time, saves, clicks). Channels it watches:
  `brand	rends.json`. Open either file any time to see the same notes the team sees.
- Status shows on the Studio's Mail Club card; log: `social\_automation.log`.
- Change the time or boards in `brand/site.json` → `"social"`.
- Turn it off: Task Scheduler → **Brightbyte Social Posts** → Disable.
- A sound from TikTok's library can't be added by Buffer; our videos already have music.

## Google: get found (you do this part, once, 10 minutes)
1. Go to search.google.com/search-console, **Add property → Domain** → `brightbytestudio.com`.
2. Google shows a TXT record. Add it where you bought the domain (like the Vercel/Resend ones), then
   click **Verify**.
3. **Sitemaps** → enter `sitemap.xml` → Submit. Google starts reading the site within a few days.
4. Optional, same idea for Bing: bing.com/webmasters → **Import from Google Search Console**.
5. Once the book is on Amazon, put its link in `website/assets/js/config.js`: links from Amazon
   back and forth help both.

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
