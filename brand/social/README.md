# Brightbyte social kit

One brand, the same everywhere. The images in this folder are made by
`.venv\Scripts\python.exe tools\make_social_kit.py` (no credits). The agents never post: you do.

## 1. Claim the same name everywhere (one afternoon)
Use **@brightbytebooks** everywhere. If a platform has it taken, use **@brightbyte.books** there (or **@brightbytebooksofficial** where dots aren't allowed); never a different name.
Same name, same picture, same link, everywhere:

| Platform | Why | Profile picture | Banner |
|---|---|---|---|
| Instagram | parents, the main home for posts | `profile_1080.png` | (none) |
| TikTok | short Pip clips | `profile_1080.png` | (none) |
| Pinterest (business account, free) | teachers and parents searching for printables | `profile_1080.png` | (none; boards below) |
| YouTube | the clips, later read-alouds | `profile_1080.png` | `banner_youtube_2560x1440.png` |
| Facebook page | grandparents, homeschool groups | `profile_1080.png` | `banner_facebook_1640x624.png` |
| X / Threads (optional) | reserve the name | `profile_1080.png` | `banner_x_1500x500.png` |

**The link in every bio is `https://brightbytestudio.com`**, never Amazon directly. The site
sends people to the books, and it's where they join Pip's Mail Club, the one audience you own.

## 2. Bios (paste as-is)
**Instagram** (150 max):
> Picture books about the AI in your house. Pip guesses, Remi checks. Ages 3 to 7.
> Free printables and Pip's monthly letter ↓

**TikTok** (80 max; a personal account gets no clickable link until 1,000 followers, so the address is in the words):
> AI picture books for ages 3 to 7. Free printables: brightbytestudio.com

**X / Threads** (160 max):
> Picture books about the AI in your house, for ages 3 to 7. A robot who doesn't know everything, and a boy who checks. Free printables at the link.

**Pinterest** (500 max):
> Brightbyte Books makes the Pip and Remi picture books for ages 3 to 7: stories about the speaker, the robot vacuum, the router and the other clever machines in a family's house. Free coloring pages and classroom activities about AI, for parents, grandparents and teachers, with a new one every month.

**YouTube / Facebook "About":**
> Picture books about the AI in your house, for ages 3 to 7.
> Remi asks a lot of questions. Pip is a little AI robot who doesn't know everything, so when he isn't sure he says "Let's find out." Each book picks one machine kids really see at home and one idea about it a five-year-old can say back to you at dinner.
> Free printables and Pip's monthly letter for grown-ups: brightbytestudio.com
> Our books are written and illustrated with AI tools, then read, checked and edited by a person.

## 3. The pinned post (first post on every platform)
Image: `banner_x_1500x500.png` cropped square, or the book cover.
> Remi asks a lot of questions. Pip is a little AI robot who doesn't know everything.
> Together they find the clever machines in a family's house, one book at a time.
> Free coloring pages and a monthly letter from Pip for grown-ups: link in bio.

## 4. The standing weekly rhythm (studio-level, not one book)
**This now runs itself** every Saturday (tools/weekly_social.py → Buffer). The table below is what it makes.

Three posts a week. Every post points to the website, not to one product.

| Day | Series | What | Assets |
|---|---|---|---|
| Monday | **Which machine is it?** | One machine from Remi's house, one plain sentence on how it works, one question to ask at dinner. Rotate: speaker → robot vacuum → tablet → router → the birds at the window. | `post_machine_*.png` |
| Wednesday | **Printable Wednesday** | A coloring page or activity, "free at the link". This is what grows Pip's Mail Club. | Mail Club packs, `website/free/` |
| Friday | **From the books** | One page from a book plus its say-along line ("Pip guesses. Remi looks."). On launch weeks: the news. | book `preview/page_NN.png`, `marketing/videos/clip_01.mp4` |
| 1st of the month | **Pip's letter is out** | The month's big idea, one line, link to join. | the month's coloring page |

Example Monday captions (voice: short, concrete, one small joke, no hype):
- *Speaker:* "The kitchen speaker learned to understand words by listening to lots and lots of people talk. Ask at dinner: what word would be hardest for it?"
- *Robot vacuum:* "The robot vacuum makes a map of the floor. Bump, turn, bump, turn. Ask at dinner: what would trick it?"
- *Tablet:* "The tablet can tell that's a cat. It has looked at lots and lots of cat pictures. Ask at dinner: how would you teach it 'dog'?"
- *Router:* "The router is the house's mail sorter. Messages go in, out, and to the right room. Ask at dinner: where does a message go when you press send?"

Hashtags (pick 3 to 5, never a wall): #PipAndRemi #AIForKids #PictureBooks #KidLit #STEMForKids #TeachersOfInstagram #HomeschoolIdeas #Kindergarten

## 5. Pinterest boards (covers in this folder)
| Board | Cover | Pin to it |
|---|---|---|
| Free AI printables for kids | `pin_board_printables.png` | every coloring page and activity (link: brightbytestudio.com/free) |
| AI for kids, explained simply | `pin_board_ai_for_kids.png` | the Monday "Which machine is it?" posts |
| Classroom activities about AI | `pin_board_classroom.png` | teacher sheets |
| Pip and Remi books | `pin_board_books.png` | covers and pages, linking to the website |

Profile cover (Edit profile → Cover): `pinterest_cover_1920x1080.png`.
Board covers: Pinterest only lets a board use one of its own pins as the cover, so pin each
`pin_board_*.png` to its board first (link: brightbytestudio.com), then **Edit board → Change cover**.

Board descriptions (paste as-is; Pinterest searches them, so they carry the words parents and teachers type):

- **AI for kids, explained simply:** How does the smart speaker know what you said? How does the robot vacuum find the couch? Short, plain answers about the AI kids meet at home, for ages 3 to 7, each with one question to ask at dinner. From the Pip and Remi picture books at brightbytestudio.com.
- **Free AI printables for kids:** Free printable coloring pages and activity sheets starring Pip the robot and Remi, for preschool and kindergarten (ages 3 to 7). Print them for the kitchen table, a rainy afternoon or the classroom. A new one every month at brightbytestudio.com/free.
- **Pip and Remi books:** Pages from the Pip and Remi picture books for ages 3 to 7. Remi asks a lot of questions. Pip is a little AI robot who doesn't know everything, so when he isn't sure he says "Let's find out." Each book is about one machine kids see at home.
- **Classroom activities about AI:** Screen-free lessons about AI for Pre-K to Grade 2: a guess-and-check game, questions to talk about, about 20 minutes each. Free for teachers and homeschool families, from the Pip and Remi books at brightbytestudio.com.

## 6. Teachers Pay Teachers (free store)
Open a free seller account at teacherspayteachers.com as **Brightbyte Books**. List the classroom
sheets as **free** resources (free products are how new stores get found and followed):
- Title: *Pip Guesses, We Look: an AI guess-and-check game (Pre-K to Grade 2)*
- Description: "A 20-minute classroom game about how AI makes guesses and why people check. Steps, questions to ask, no tech needed. Goes with the picture book *Remi and the AI Bot*, and works fine without it."
- File: `website/free/remi-and-the-ai-bot/teacher-activity-sheet.pdf` · Grades: PreK, K, 1, 2 · Subjects: Computer Science / Technology, Critical Thinking
- Thumbnail: `website/free/remi-and-the-ai-bot/teacher-activity-sheet.webp` (or a screenshot of the PDF)
Add each new book's classroom sheet the same way.

## 7. Rules that keep the brand safe
- Posts are for grown-ups. Never ask kids to comment, follow or share personal details, and turn on each platform's "audience: not made for kids" setting unless a post truly is for kids.
- When a platform asks whether content is AI-generated, say **yes** for Pip and Remi art and clips.
- No prices, "best seller", star ratings or review requests in posts.
- Reply to comments like Pip would: honest, warm, a little funny. If you don't know, say "Let's find out."
