# Brightbyte Books — Start Here

An AI-agent studio that makes **coloring books** and **picture books** starring **Pip** (a friendly
AI robot) and **Remi** (a curious boy). Every book teaches kids **one real idea about AI in their
everyday world**, through a story or pages they recognize, never a lecture. The team makes
print-ready files for **Amazon KDP**; you review them and press Publish.

---

## Everyday use: Brightbyte Studio

**Double-click `Brightbyte Studio.bat`.** Your browser opens the Studio at http://127.0.0.1:8787.
Keep the black window open while you use it; close it to stop.

| You want to... | In the Studio |
|---|---|
| Make a coloring book | **Coloring book** → pages → title → topic → **Make this book** |
| Make a picture book | **Picture book** → story pages → topic → **Make this book** → 3 concepts appear → **Make this one** |
| Watch it work | Production line lights up, Pip narrates, every page appears as it's drawn |
| Change something | Open the book → **Request changes** → type what you want → **Revise this book** |
| Get the files | **Ready for Amazon** → Interior PDF · Cover PDF · KDP listing text · Open folder |
| Market a finished book | **Ready for Amazon** → **📣 Make marketing kit** (click twice to confirm) |
| Add story ideas | **💡 Idea inbox** (or edit `story-ideas.md`) |

Nothing is ever uploaded or published by the agents. That's always you, on kdp.amazon.com.

---

## What things cost (roughly)

| Book | Higgsfield credits | AI spend (hard cap) | Time |
|---|---|---|---|
| Coloring book, 40 pages | ~45–55 | up to $18 | ~30 min |
| Picture book concepts | 0 | up to $4 (usually ~$1) | ~3 min |
| Picture book, 12 pages | ~20–25 | up to $14 | ~30 min |
| Revise a book | 0 unless repainting | up to $8 (usually ~$3) | ~10 min |
| Marketing kit | ~12 (2 clips on Grok Lite; ~17 if a clip falls back to Kling Turbo) | up to $5 | ~15 min |

Art uses the Higgsfield account you're signed into in the Claude app (Plus plan credits).
AI spend uses the Anthropic API key in `.env`.

---

## Launch and growth
- **The playbook:** `docs/launch-playbook.html`: every step from publishing to growing the series,
  as a tick-off list (also published as a private page in your Claude artifacts).
- **Brand social kit:** `brand/social/`: profile picture, banners, Pinterest board covers, "Which
  machine is it?" post images, and `README.md` with bios, the pinned post, the weekly rhythm and the
  Teachers Pay Teachers listing. Rebuild the images: `.venv\Scripts\python.exe tools\make_social_kit.py`
- **Kindle eBook:** `tools/build_ebook.py books/<book>` (see SETUP.md, step 8).
- **Brand rules:** author Brightbyte Books · series Pip and Remi · ages 3 to 7 · free KDP ISBN.

## The marketing kit (per book, in `books/<book>/marketing/`)
| Piece | Where it goes | Your step |
|---|---|---|
| **A+ Content images** + `aplus_copy.md` | KDP → Marketing → A+ Content Manager | Upload images, paste the text, submit |
| **2 short vertical clips** (`videos/clip_NN.mp4`) | TikTok, Reels, Shorts | Add music in the app, post (following `content_plan.md`) |
| **Content plan** (4 weeks) | Your calendar | Post 3x a week |
| **Free printable coloring page** (PDF) | Pinterest, your site, parent groups | Share as a free download that points to the book |
| **Teacher activity sheet** (PDF) | Homeschool groups, Teachers Pay Teachers, schools | Share free, mention the book |
| **Reviewer copy** (watermarked PDF) + `review_outreach.md` | Teachers, librarians, advance-reader services | Send the emails. Ask for honest reviews only, never paid, swapped or from close family |
| **Ads keywords** (`ads_keywords.md`) | KDP → Marketing → Amazon Ads | Start an automatic campaign at $5–10/day; after 14 days move winners to manual |
| **Author Central bio** (`marketing/author_central_bio.md` + logo) | author.amazon.com | Claim your book, paste the bio (needs a live book) |

The agents never post, upload, email or start ads. Those are always your steps.

## The website (brightbytestudio.com)
The home of the whole series, in `website/`: a picture book you scroll. Meet Remi and Pip ("Let's find
out!"), a walk through Remi's house where Pip shows the clever machine in each room, "One book. One
big idea.", the bookshelf with a look inside, Pip's Mail Club at dusk, and The End. Plus `/free/`
(free printables), `/privacy/` and a 404 page. Built with GSAP; it stays still for visitors who
turn motion off, and works on phones.
- **See it locally:** `.venv\Scripts\python.exe -m http.server 8790 --directory website`, then open
  http://localhost:8790
- **Publish it:** see SETUP.md, "Website on Vercel". After the first setup, every push republishes it.
- **The only file you edit:** `website/assets/js/config.js`: each book's Amazon link. Until it's
  filled in, the book button says "Coming soon to Amazon". Until Resend's keys are in Vercel, the
  sign-up box says "opens very soon" and saves nothing.
- **Add a new book or new art:** add it to `tools/build_website_assets.py` and run it; add the book to
  the shelf in `website/index.html`, and add it as one more item in the page's book list for Google
  (the `ItemList` in the `ld+json` block, plus `hasPart` of the series).
- **SEO is for the whole studio**, not one book: titles and descriptions sell Brightbyte and the Pip
  and Remi series; each book is one item in the collection.
- Book back pages now end with "Free coloring pages and activities: brightbytestudio.com/free"
  (from `brand/site.json`).

## Social autopilot (weekly, Instagram + TikTok + Pinterest via Buffer)
Every Saturday the **Social Director** plans next week: Monday "Which machine is it?" (an animated
zoom into Remi's house + a carousel), Wednesday "Printable" (image + pin), Friday "From the books"
(an animated book-page video). The line editor and Marketing Check review it; `tools/make_social_week.py`
renders it (no credits; music from `brand/music/`); `tools/weekly_social.py` publishes the media on
the website and schedules everything in Buffer. You review in Buffer. Setup: SETUP.md.
- Make next week now: `.venv\Scripts\python.exe book_team.py --social` (plan + render only)

## Pip's Mail Club (monthly goodies)
A free monthly email for **grown-ups** (parents and teachers; never children). Each month's pack is a
letter from Pip, a coloring page and an activity sheet, all built around one big idea.
**Autopilot:** on the 20th of each month Windows runs the whole thing (`tools/monthly_club.py`): the
team makes next month's pack, it's published to the website, and the letter waits in Resend as a
draft. You get a Windows notice; you read it in Resend and press Send. Details: SETUP.md, step 9.
The manual way, still available:
1. In the Studio's **Pip's Mail Club** card, pick the month (an optional topic too) and click
   **Make this month's goodies** twice. Cost: ~1–2 Higgsfield credits + up to $4 AI, about 10–15 min.
   (Terminal: `.venv\Scripts\python.exe book_team.py --goodies --month 2026-12`)
2. The team writes it, draws the coloring page, checks the art and words, and builds
   `goodies/<YYYY-MM>/`: `goodies_pack.pdf` (3 pages), `coloring_page.pdf`, `activity_sheet.pdf`,
   `email.md`. It also copies the pack to `website/club/<month>-<random>/goodies_pack.pdf`.
3. **You:** save a version and push it, so Vercel publishes the pack and its link works.
4. **You:** open **✉ Email draft** in the card → **Preview the email** → **Make the draft in Resend**
   → **Open the draft in Resend** → send yourself a test → press Send. The agents never send email.
The club runs on **Resend**: the website's sign-up box (`website/api/`) adds people as unconfirmed and
emails a "tap to say yes" link; only people who tap it get letters. Every letter has an unsubscribe link.
The site address comes from `brand/site.json` (`url`). Months never repeat an idea.

## The team (20 agents)

**Showrunner** (lead, plans and delegates) ·
Story: **Concept Editor**, **Story Architect**, **Author**, **Line Editor** (makes every word sound
human), **Learning Check** (would a 5-year-old actually learn it?), **Idea Checker** (accuracy +
kindness) ·
Art: **Art Director**, **Illustrator**, **Page Artist** (coloring), **Art Critic** ·
Production: **Layout**, **Page Check** (looks at every finished page), **Cover**, **Preflight** ·
Publishing: **Amazon Listing** ·
Marketing: **Strategist**, **Videographer**, **Marketing Check** (on cheaper models; video uses the
cheapest Higgsfield model, Grok Lite, with Kling Turbo only as a fallback) ·
Mail Club: **Goodies Maker** (the monthly pack and email draft) · Social: **Social Director** (next week's posts and captions).
Defined in `book_team.py`.

## How every story teaches (the rules are in `book_team.py`, TEACHING_RULES)
One **big idea** in 8 kid words · tied to something the child already does ("just like you learned
dogs by seeing lots of dogs") · **shown** in the pictures with a few countable examples · said
plainly **once** · a **say-along line** repeated 3+ times · Remi does the thinking, and one page asks
the reader · Remi uses the idea on something new at the end · easy words, one beat per page
(12–30 words, max 35). Concept cards in the Studio show the big idea and say-along line up front.

## Quality gates (automatic)
- **Learning Check** reads the story as a 5-year-old would. If that child couldn't say the big idea
  back, the story is rewritten **before** any art is paid for.
- **Art Critic** fails off-model or messy art; pages get repainted.
- **Idea Checker** fails inaccurate, preachy or scary content.
- **Line Editor** rewrites anything that sounds AI-written (rules: `brand/voice.md`).
- **Page Check** looks at every finished page; text may never cover faces or action.
- **Preflight** (`tools/preflight.py`) checks KDP rules: sizes, bleed, fonts embedded, page count,
  art resolution, words fit the pictures, no repeated pages, listing matches the cover, AI disclosure.

---

## The brand
- **Characters:** model sheets in `brand/refs/` (Pip, Remi). Reusable art in `brand/art/`.
- **Pip's face (locked):** a **warm cream glowing screen** with big dark-brown eyes, a small smile and
  rosy cheeks — `brand/refs/pip-reference-sheet.png` + `brand/refs/pip-pose.png`. A dark/black screen
  is off-model; the Art Critic and Marketing Check fail it automatically.
- **Logo:** hand-lettered master `brand/marketing/logo_master.png` (transparent). Every size is cut
  from it (`logo_600x180.png`, `logo_transparent.png`); never retype the name in a font.
- **Style:** soft painterly retro-futurism, mint · peach · warm gold.
- **Voice:** `brand/voice.md` (banned AI phrases, before/after examples).
- **Typography (decided):** `brand/typography.json`. Story text **Fraunces Soft 21 pt** (never
  shrunk; long text gets trimmed), titles **Lilita One**, notes **Andika**.
- **Formats:** coloring 8.5×11 B&W · picture book 8.5×8.5 premium color, full bleed.

---

## Folder map
```
Brightbyte Studio.bat   <- double-click to start
books/                  <- one folder per book (art, PDFs, KDP listing, previews, run log)
goodies/                <- Pip's Mail Club: one folder per month (pack PDFs, email draft)
website/                <- brightbytestudio.com (Vercel republishes it on every push)
brand/                  <- refs, art, fonts, voice.md, typography.json
tools/                  <- print tools: interior, cover, preflight, preview (+ Higgsfield API fallback)
studio/ + studio_server.py  <- the Studio
book_team.py            <- the agent team
story-ideas.md          <- your idea inbox
SETUP.md                <- setup, KDP publishing steps, troubleshooting
_archive/               <- old tests and drafts (safe to ignore)
```

---

## Where things stand (2026-11-17)
- ✅ Studio, agent team, print tools, brand system all working and tested.
- ✅ Coloring pilot **"Pip's Big Little World"** (6 pages): ready, preflight passes.
- ✅ Picture-book pilot **"The Night the Wi-Fi Went Quiet"** (6 pages): tested end to end.
- ✅ 3 concepts for the real Wi-Fi book are waiting in the Studio ("… (3 ideas)").
- Pilots are tests. Don't publish them; make full-length books. (The Wi-Fi pilot's story pages still
  show the old dark-screen Pip; new books use the locked cream face.)

## Next steps
1. ✅ **KDP account created.** Make sure the bank account and tax interview are finished in
   kdp.amazon.com → Your Account (both are required before you can publish).
2. ✅ **Story font decided: Fraunces Soft** for every story book.
3. **Pick the first real picture book.** Suggestion: your idea **"Remi and the AI Bot"** (how Remi
   meets Pip) as book #1 of the series, then the Wi-Fi mystery as #2.
4. **Make a full 40-page coloring book.**
5. Order a **proof copy** of each book from KDP before publishing.
