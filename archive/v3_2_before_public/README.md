# Jolly Bot — the original chat bot, plus /play

This restores the original message reactions, replies and picture commands. The guessing game is an optional feature members open with **`/play` whenever they want**. The only automatic daily post is the **Christmas countdown**.

Read **[UPDATE_SETUP.md](UPDATE_SETUP.md)** to update your existing working installation. Keep your current Discord application, token, Netlify project and Interactions Endpoint URL.

| Member action | Behavior |
| --- | --- |
| Ordinary chat or an image-only message | Jolly Bot adds its original 🎄 reaction |
| `jolly`, festive emojis, `rudolph`, `ho ho ho`, etc. | Original responses from the existing `responses.py` and phrase list |
| `help` | Classic commands plus clear instructions for the optional game |
| `!generatejolly` / `!generatejollyimage` | An original Jolly Bot picture |
| `?rudolph`, `?jolly`, etc. | Original-style private DM reply |
| `jolly secret` / `!jollyart` | Extra secrets and Christmas text art |
| `/play` or `!play` | Start a fresh private guessing round whenever you want |
| `/guess` | Reopen the current round; adding a word submits it directly |
| `/hint` | Reveal another free clue immediately, up to three per round |
| `/jollyscore` or `!jollyscore` | Open private game progress |
| `/share` | Spoiler-free color card |
| `/lastgame` | Your last completed game's answer |
| `/leaderboard` | Public game board after December 25 unlocks |

Every round has **five guesses**. `/play` again starts a fresh round, including on the same day. Words are selected from the existing fifteen-word Christmas pack without repeating until that member has cycled through it. There are no daily game announcements, midnight resets, timed hint unlocks, or calendar restrictions on playing. A form from an older round cannot spend a new round's guesses.

The existing 1–100% heat engine, 100 preset replies and accepted aliases are retained. Correct answers display **HOT HOT HOT! You got it!**, the original animated success card, and the requested **56-frame `images/Tsq5.gif`** from the supplied GIFER page. The real animation is already included. You can replace that file with another real GIF, keeping its name, then redeploy Netlify. The static preview originally attached in chat is preserved separately in the archive.

Game points use the **best result per word**: best heat × 10 plus 500 for solving, with a maximum of 1,500 per word. Improved records add only the difference. Repeat rounds are welcome, but cannot farm the same word's points repeatedly. With the current fifteen-word pack, the maximum remains 22,500. Chat, images, reactions and help earn zero game points. Equal points and unique-word solves share rank; additional practice does not penalize a tie.

Existing game points in the same Netlify Blobs store are read and merged by maximum for each word, rather than added twice. The old daily-game records are preserved. The original legacy chat-score JSON also remains preserved and is not added to the game board.

The public Christmas board still becomes available on December 25 via a command. It is **not posted automatically**. The only scheduled announcement is one Christmas countdown per day, December 1–25, 2026, in **`1395104693847326941`**, using America/Chicago time. The five-minute scheduled check deduplicates the daily post. It never posts a game, target word, clue, Advent activity, leaderboard or `@everyone` mention.

## How the same bot gets both features

| Runtime | Responsibility |
| --- | --- |
| Existing Netlify project | `/play`, private rounds/buttons, game points, GIF assets, countdown |
| `python main.py` on your PC or an always-on worker | Original chat replies, 🎄 reactions, image commands and online presence |

These are the **same Discord bot account**, using the same token. Slash-command interactions continue going to the Netlify endpoint; ordinary message events arrive through the Python client's Gateway connection. The Python worker does not register or overwrite slash commands and never writes game scores.

Netlify Functions do not keep this Python message listener running continuously. Updating Netlify alone updates the game/countdown but cannot restore message reactions. Run the chat process where the old Python bot used to run, on your PC while it is on, or on a continuously running worker. An optional Render worker configuration and Dockerfile are included. Only run **one** copy of the Python chat worker to avoid duplicate replies.

The old Advent activity and holiday event schedule stay archived, as requested. `!advent` explains that and points members to the game; it does not restart the activity. There is no Python daily scheduler.

The original source remains in `archive/legacy_before_guessathon/` and the original pictures remain in `images/`. The uploaded root main/requirements were also backed up under `archive/before_classic_restore/`, and the previous daily-game server source/tests under `archive/daily_game_before_on_demand/`.

Checks:

```powershell
npm.cmd ci
npm.cmd test
py -3 -m pip install -r requirements.txt
py -3 -m unittest discover -s tests_classic -v
```

See [TESTING.md](TESTING.md) for the verification scope. No live account settings were changed while preparing this update.
