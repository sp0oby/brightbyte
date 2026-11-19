# Pip finds the AI in your house

Ready-to-post vertical videos (1080x1920, about 20 s, music, captions burned in).
Each `out/<id>.mp4` has a matching `out/<id>.txt` with the Instagram and TikTok captions.

| # | Video | Hook | Big idea |
|---|---|---|---|
| 1 | `01-robot-vacuum.mp4` | How does the robot vacuum know where the couch is? | It learns the room one bump at a time. |
| 2 | `02-kitchen-speaker.mp4` | How does the speaker know what you said? | It learned words from lots of voices. |
| 3 | `03-tablet-cat.mp4` | How does the tablet know that's a cat? | AI learns from lots of examples. |
| 4 | `04-router.mp4` | Where does a message go when you press send? | The router sends your messages out and back. |
| 5 | `05-map-app.mp4` | How does the map know the fastest way to Grandma's? | It guesses the best way. People still watch the road. |
| 6 | `06-music-app.mp4` | How does the music app know what songs I like? | It learns from what you choose. |
| 7 | `07-next-word.mp4` | How does the phone guess your next word? | It guesses the next word. You choose. |
| 8 | `08-weather.mp4` | How does the weather app know it might rain? | A forecast is a very good guess. |
| 9 | `09-translator.mp4` | How can a phone help two friends talk? | It helps people understand each other. |
| 10 | `10-puppy-or-muffin.mp4` | Puppy or muffin? | AI can mix things up. People check. |
| 11 | `11-learning-from-examples.mp4` | How does an AI learn? | AI learns from lots of examples. |
| 12 | `12-guess-and-check.mp4` | Is Pip always right? | Pip guesses. Remi looks. |
| 13 | `13-meet-pip.mp4` | This is Pip. | Let's find out. |
| 14 | `14-meet-remi.mp4` | This is Remi. | Ask a question. Find out. |
| 15 | `15-thermostat.mp4` | How does the house know when to get warm? | It learns your family's routine. |
| 16 | `16-video-suggestions.mp4` | Why does the app show more dinosaur videos? | It learns from what you watch. |
| 17 | `17-misheard.mp4` | What happens when the speaker hears wrong? | AI can make mistakes. We check. |
| 18 | `18-stop-sign.mp4` | How can a car spot a stop sign? | Machines learn signs. People stay careful. |
| 19 | `19-people-in-charge.mp4` | Who teaches the AI? | People make AI. People are in charge. |

Rebuild one: `python tools/make_episode.py <id>` (clips live in `clips/`, start frames in `frames/`).
A shot's optional `max_s` in episodes.json trims a clip that drifts at the end.

## Extras

- `extras/pip-waves-loop.mp4`: Pip and Remi wave hello (5 s, loops). Good for a Story or profile intro.
- `extras/remi-peeks-loop.mp4`: Remi peeks through a magnifying glass (5 s, loops).

Overview of every episode: `out/all_episodes.jpg`.

## On the autopilot

Approved 2026-11-19. Two episodes go out every week, **Tuesday and Saturday**, at the usual post time (Instagram
reel, TikTok, Pinterest pin to the website's free page), added to each week by
`tools/library_episode.py`, which `tools/weekly_social.py` runs on its own. "Meet Pip" and
"Meet Remi" go first; an episode about the same machine as that week's Monday post waits a week.
`schedule.json` records which day got which episode (19 episodes = about 10 weeks, into late January 2027).
To skip or reorder one, edit `schedule.json` before Saturday's run.
