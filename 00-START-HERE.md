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

Art uses the Higgsfield account you're signed into in the Claude app (Plus plan credits).
AI spend uses the Anthropic API key in `.env`.

---

## The team (14 agents)

**Showrunner** (lead, plans and delegates) ·
Story: **Concept Editor**, **Story Architect**, **Author**, **Line Editor** (makes every word sound
human), **Idea Checker** (accuracy + kindness) ·
Art: **Art Director**, **Illustrator**, **Page Artist** (coloring), **Art Critic** ·
Production: **Layout**, **Page Check** (looks at every finished page), **Cover**, **Preflight** ·
Publishing: **Amazon Listing**.
Defined in `book_team.py`.

## Quality gates (automatic)
- **Art Critic** fails off-model or messy art; pages get repainted.
- **Idea Checker** fails inaccurate, preachy or scary content.
- **Line Editor** rewrites anything that sounds AI-written (rules: `brand/voice.md`).
- **Page Check** looks at every finished page; text may never cover faces or action.
- **Preflight** (`tools/preflight.py`) checks KDP rules: sizes, bleed, fonts embedded, page count,
  art resolution, words fit the pictures, no repeated pages, listing matches the cover, AI disclosure.

---

## The brand
- **Characters:** model sheets in `brand/refs/` (Pip, Remi). Reusable art in `brand/art/`.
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
- Pilots are tests. Don't publish them; make full-length books.

## Next steps
1. ✅ **KDP account created.** Make sure the bank account and tax interview are finished in
   kdp.amazon.com → Your Account (both are required before you can publish).
2. ✅ **Story font decided: Fraunces Soft** for every story book.
3. **Pick the first real picture book.** Suggestion: your idea **"Remi and the AI Bot"** (how Remi
   meets Pip) as book #1 of the series, then the Wi-Fi mystery as #2.
4. **Make a full 40-page coloring book.**
5. Order a **proof copy** of each book from KDP before publishing.
