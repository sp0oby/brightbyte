# KDP listing packet: Remi and the AI Bot

Copy each field into kdp.amazon.com > Create > Paperback. Nothing has been uploaded. Title,
subtitle and reading age below match the cover exactly; don't retype them, paste them.

---

## 1. Paperback details

| KDP field | Paste this |
|---|---|
| Language | English |
| Book title | Remi and the AI Bot |
| Subtitle | A Pip and Remi Story |
| Series name | Pip and Remi (type it EXACTLY like this on every book, forever: Amazon builds the series page from it) |
| Series number | 1 |
| Series setup (book 1 only) | **Main content**, a new series, **Ordered**, this book = 1. Series description: paste the text below (also kept in `brand/series.md`). |
| Edition number | leave blank |
| Author (primary) | Brightbyte Books |
| Contributors | none |
| Publisher / imprint | Nothing to type. With the free KDP ISBN, Amazon shows "Independently published". The brand still shows through the author name, the series and the cover. |

### Series description (Amazon's series page; entered once, with this first book)

Kids today grow up talking to speakers, watching robot vacuums and asking tablets questions. The Pip and Remi books help them understand what those machines are actually doing, in words a five-year-old can say back to you at dinner.

Remi asks a lot of questions. Pip is a little AI robot who doesn't know everything. When he isn't sure, he says, "Let's find out." Each book takes one machine kids really see at home and one big idea about it: AI learns from lots of examples. It makes guesses. Guesses can be wrong, so people check.

The goal isn't to make kids afraid of technology or amazed by it. It's to make them curious and a little bit careful: to ask how it knows, and to look for themselves.

At the back of every book: a page for grown-ups explaining the idea, questions to ask, a game to play together and pages to color. For ages 3 to 7.

## 2. Description (127 words, paste as plain text)

How does Grandma's robot know that's a cardinal? He didn't even look.

Remi comes to stay at Grandma's and finds Pip, her new AI helper, sitting by the kitchen window with his eyes shut, naming every bird that sings. Chickadee. Cardinal. Blue jay. Remi decides he must be magic. Pip says no. He learns by listening to bird song after bird song, so he makes really good guesses.

Then comes a bright, cheery whistle. "Robin!" says Pip. "I'm sure!" Remi looks up. The bird is gray.

A copycat bird fools Pip, and Remi is the one who catches it.

At the back: a page for grown-ups on how helpers like Pip make their guesses, three questions to ask, a game to play together, and two pages to color.

## 3. Publishing rights

I own the copyright and I hold the necessary publishing rights.

## 4. Primary audience

| KDP field | Answer |
|---|---|
| Sexually explicit images or title | No |
| Reading age, minimum | 3 |
| Reading age, maximum | 7 |
| Matches the cover | "Ages 3 to 7" |
| Grade range (for retailer listings, if asked) | Preschool to Grade 2 |

## 5. Keywords (7 boxes, one phrase per box)

1. AI picture book for kids
2. robot story for kids ages 3-7
3. how artificial intelligence works for children
4. bird watching book for kids
5. mockingbird copycat bird story
6. grandma and grandson picture book
7. critical thinking book for kindergarten

Notes: AI-explained-for-kids picture books exist, and so do backyard birding picture books, but a
quick search found none that put the two together. Keywords 1 to 3 reach parents shopping for the
AI topic; 4 to 6 reach the bird and family-story shoppers. No brand names, no claims, no repeats of
words already in the title.

## 6. Categories (KDP lets you pick up to 3)

1. Children's Books > Science, Nature & How It Works > Technology (or Juvenile Fiction / Science & Technology)
2. Children's Books > Animals > Birds (or Juvenile Fiction / Animals / Birds)
3. Optional third: Children's Books > Science Fiction & Fantasy > Robots (or Juvenile Fiction / Robots)

If KDP's picker only offers two, take 1 and 2.

## 7. Print options (picture book, from book.json "spreads")

| KDP field | Choose |
|---|---|
| ISBN | Get a free KDP ISBN (Amazon-only; it stays with this paperback for good) |
| Ink and paper type | Premium color, white paper |
| Trim size | 8.5 x 8.5 in (21.59 x 21.59 cm) |
| Bleed settings | Bleed (PDF only) = YES |
| Cover finish | Glossy |
| Manuscript | interior.pdf from this folder |
| Cover | cover.pdf from this folder ("Upload a cover you already have") |

## 8. Suggested list price

**$12.99 USD** (set other marketplaces from it with KDP's auto-convert).

Reasoning: square full-color picture books sell at $11.99 to $14.99, and at about 28 to 32 premium
color pages $12.99 leaves roughly $4 royalty per copy at 60% after printing (about $3 to $4); check the exact figure in
KDP's royalty calculator once the interior is uploaded.

## 9. AI-content disclosure

KDP asks: "Did you use AI-based tools to create this book's content?" Answer **Yes**.

| Content type | Answer | What happened |
|---|---|---|
| Text | **AI-generated** | The story, back-matter and listing words were written by the studio's AI agents, then reviewed and approved by a person. |
| Images | **AI-generated** | Every illustration and the cover art were made with an AI image tool, then reviewed and approved by a person. |
| Translations | None | |

If KDP asks which tools: text by Claude (Anthropic); images by Higgsfield.

Why not "AI-assisted": KDP's "AI-assisted" option is only for content a person created and then used
AI to edit or refine. Here the agents wrote the words and made the pictures, so both are
"AI-generated". A person reviewing it doesn't change that answer. This disclosure is not shown to
buyers.

---

## Before you press Publish

- Run preflight (`python tools/preflight.py books/remi-and-the-ai-bot-picture-1118-1155`) after the
  interior and cover are built; it checks this packet against the cover.
- Order a proof copy first and check the colours and the trim on a real printed page.
- Bank account and tax interview must be finished in Your Account.

---

## 10. Kindle eBook (second format, same Amazon page)

Make it after the paperback is live, so Amazon links the two formats on one page.

| KDP field | Do this |
|---|---|
| Create | KDP → **+ Create** → **Kindle eBook** |
| Title, subtitle, series, author, description, keywords, categories, reading age | Exactly the same as the paperback (copy from sections 1–6). Series: **Pip and Remi**, number 1 |
| ISBN | None needed (Amazon gives eBooks their own ID) |
| Make the file | Install Amazon's free **Kindle Create** → **New project** → **Comics / Kids' / fixed layout** (the wording may differ) → import `ebook/ebook.pdf` → **Publish** → it saves a `.kpf` file |
| Manuscript | upload the `.kpf` |
| Cover | upload `ebook/cover.jpg` (2560 x 2560) |
| Preview | open the Kindle Previewer and flip through every page on the "tablet" view |
| KDP Select | **Yes** for the first 90 days: the book joins Kindle Unlimited (families read free; you're paid per page read). You can leave after 90 days. |
| Price | **$3.99**, **70% royalty** |
| Delivery fee | Amazon charges about $0.15 per MB on 70% eBooks. `ebook.pdf` is about 4.5 MB, so roughly $0.70 a sale: you keep about $2. If the Kindle file comes out much bigger, tell Claude and it will shrink the pages. |

Rebuild the eBook files any time the book changes: `.venv\Scripts\python.exe tools\build_ebook.py books\remi-and-the-ai-bot-picture-1118-1155`
