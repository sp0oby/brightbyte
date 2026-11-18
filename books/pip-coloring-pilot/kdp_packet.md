# KDP Upload Packet: Pip's Big Little World

Copy-paste reference for the KDP paperback setup. Nothing here has been uploaded. Items marked
**[YOUR DECISION]** need the owner's choice before publishing.

---

## 1. Book details

| KDP field | Enter |
|---|---|
| Language | English |
| Book title | Pip's Big Little World |
| Subtitle | A Coloring Book |
| Series name | Pip's Big Little World |
| Series number | 1 |
| Edition number | (leave blank) |
| Author / primary contributor | Brightbyte Books |
| Publisher (imprint) | Brightbyte Books |
| Contributors (optional) | Illustrator: Brightbyte Books (optional; may be left blank) |

Note: KDP's "Author" field expects a person's name or pen name. "Brightbyte Books" is entered
here because that is the author given in book.json. If KDP flags it, the owner can use a pen
name and keep Brightbyte Books as the imprint. **[YOUR DECISION]**

---

## 2. Book description (paste into KDP "Description")

How does the robot vacuum remember where it's already been? How does a phone know that's a cat?
And why did the photo app think the puppy was a muffin?

Remi wants to know. So does his friend Pip, and Pip is a robot.

This coloring book is full of the machines kids already meet: the speaker on the kitchen counter,
the map in the car, the music app that always seems to know what's next. Each big, bold page has
one short line explaining what the machine is doing, in words a five-year-old gets.

At the back there's a page for grown-ups: what's really going on in each picture, plus a question
to ask while they color.

For ages 3 to 8.

*(About 110 words. Paste as plain text.)*

---

## 3. Keywords (7 backend keyword boxes)

1. AI coloring book for kids
2. robot coloring book ages 4-8
3. artificial intelligence for kids
4. STEM coloring book for kids
5. technology book for children
6. how computers work for kids
7. preschool kindergarten robot activity book

(No trademarked brand names. Each phrase is under KDP's 50-character box limit.)

---

## 4. Categories (choose up to 3 in KDP; these 2 are recommended)

1. **Children's Books > Activities, Crafts & Games > Coloring Books**
   (Juvenile Nonfiction / Activity Books / Coloring)
2. **Children's Books > Computers & Technology**
   (Juvenile Nonfiction / Computers or Technology, General)

Optional third if KDP offers it: Children's Books > Science, Nature & How It Works > Robots / Technology.

---

## 5. Reading age and grade

- Reading age: **3 to 8 years** (matches the back cover)
- Grade range: **Preschool to Grade 3**
- Adult content: **No**

---

## 6. Print options (as built by tools/build_coloring_interior.py, build_cover.py, preflight.py)

| KDP field | Select |
|---|---|
| Format | Paperback |
| Interior & paper | Black & white interior, white paper |
| Trim size | 8.5 x 11 in (21.59 x 27.94 cm) |
| Bleed | No bleed (interior pages are exactly 8.5 x 11) |
| Cover finish | Matte or glossy **[YOUR DECISION]** |
| Manuscript | interior.pdf |
| Cover | cover.pdf (full wrap, built with KDP spine math: pages x 0.002252 in) |
| Spine text | None (spine text requires 79+ pages; this book is shorter) |

Preflight requires at least 24 interior pages, matching KDP's paperback minimum. Run
`python tools/preflight.py books/pip-coloring-pilot` and confirm PASS before uploading.

---

## 7. ISBN **[YOUR DECISION]**

- Option A: free KDP-assigned ISBN (imprint will show as "Independently published").
- Option B: your own ISBN (imprint shows as Brightbyte Books; must be purchased separately).

---

## 8. Price **[YOUR DECISION]**

- Suggested US list price: **$5.99**. Reasoning: this is a short 6-page pilot, so it should sit
  below typical full-length kids' coloring books ($6.99 to $8.99) while still leaving a royalty
  after print cost.
- Before deciding, enter your page count in KDP's pricing/royalty calculator to confirm the
  exact print cost and minimum price.
- Marketplaces: let KDP auto-convert other currencies from the US price, or set them by hand.

---

## 9. AI-content disclosure (KDP asks about this at upload)

KDP asks whether the book contains AI-generated content and wants separate answers for text,
images, and translations. Answer truthfully:

| KDP question | Answer |
|---|---|
| Does this book contain AI-generated content? | **Yes** |
| Images | **AI-generated.** All illustrations and the cover art were created with an AI image tool, then reviewed and selected by a person. |
| Text | **AI-generated.** The captions, notes, back-cover copy and description were written by AI and reviewed and edited by a person. |
| Translations | None |

Why "AI-generated" for text: KDP calls content *AI-assisted* only when **you** wrote it and used
AI to refine it. In this studio the agents write the words, so the honest answer is AI-generated,
even after editing. If you ever rewrite a book's text yourself, that book's text becomes AI-assisted.

Tool note (if KDP asks): Higgsfield for illustrations; Claude (Anthropic) for text.

---

## 10. Back cover (already in book.json)

- back_heading: How does it know?
- blurb: see `"blurb"` in book.json
- Front cover title (hand-lettered): "Pip's Big Little World" / "A Coloring Book". The KDP title
  and subtitle above match it exactly; KDP rejects mismatches.

---

## 11. Final human steps

1. Run preflight and confirm PASS.
2. Upload interior.pdf and cover.pdf, then check KDP's online previewer.
3. Order a proof copy (recommended for book #1).
4. Make the price, ISBN, cover finish and AI-disclosure decisions above, then press Publish yourself.
