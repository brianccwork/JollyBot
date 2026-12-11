# Jolly Bot 3.0 — Christmas Countdown Guessathon

The only active seasonal event is the **Christmas Countdown Guessathon**. The previous Advent calendar, holiday pings, daily image schedule, chat points, and old leaderboard are archived. Jolly Bot still chats, shares pictures, tells secrets and draws Christmas text art, without affecting anyone's game.

## Ready-made 2026 season

| Rule | Behavior |
| --- | --- |
| Puzzle dates | December 10–24, 2026, inclusive: 15 different Christmas words |
| Time zone | America/Chicago, including on a host using UTC |
| Daily allowance | Five fresh guesses per Discord member, per day |
| Entry | `/guess`, `/play`, or the persistent **Make a guess** button |
| Privacy | Guesses, feedback, history and personal scores use private ephemeral replies |
| Feedback | 1–100% semantic heat, 100 distinct preset lines, heat meter and warmer/colder trend |
| Correct answer | 100%, **HOT HOT HOT! You got it!**, and a real animated victory GIF |
| Points | Best daily heat × 10, plus 500 for solving; maximum 1,500/day and 22,500/season |
| Public standings | Sealed until December 25, 2026, at 00:00 Central |
| Shared hints | One at 00:00, a second at 08:00, a third at 16:00; all free |
| Daily announcement | One official game panel, refreshed as hints and activity change |
| Old answers | The most recent closed puzzle appears in `/yesterday` and the next daily panel |
| Other activities | Chat, pictures, art, emojis and secrets add zero points and spend zero guesses |

For example, a 40% guess gives 400 points. Improving to 85% raises the day's total to 850, not 1,250. A later 20% guess keeps 850. Solving raises the day's total to 1,500. Correct answers finish your day; the remaining guesses are unnecessary. Nothing rewards spamming chat.

Duplicates, malformed entries, blocked submissions and stale forms consume no guesses. An unfamiliar but properly formatted word is a valid guess and can be very cold. The comparison ignores case, accents, a leading article, hyphens, and terminal punctuation. Accepted aliases and plurals are explicitly listed per puzzle; a typo can be hot without being a win. Unused guesses do not carry over. Members joining mid-season can play the current word; missed days cannot be replayed for points.

## Start on Windows

1. **Stop the old bot first.** Extract the complete new `JollyBot` folder somewhere permanent. Run the new `main.py`, never the archived one. Keep one bot process running.
2. Install Python **3.11 or newer**. Python 3.12 was used for this package's automated checks.
3. Copy `.env.example` to `.env`. Set `DISCORD_TOKEN` to your existing bot token and `GUILD_ID` to your Discord server ID. The original announcement channel `1440361844471758999` is prefilled. Change it if needed. `GAME_CHANNEL_ID=0` uses that same channel; use a different channel ID for a separate game room.
4. In the [Discord Developer Portal](https://discord.com/developers/applications), open your app → **Bot** → enable **Message Content Intent** to preserve normal text interactions. Alternatively, set `ENABLE_MESSAGE_CONTENT=false`; all slash commands and game buttons still work.
5. Invite/authorize your bot with **bot** and **applications.commands** scopes. Give it **View Channel, Send Messages, Embed Links, Attach Files, and Read Message History** in both configured channels. For a thread, also allow **Send Messages in Threads**. **Add Reactions** is only needed if you enable the optional reactions setting. Administrator permission is not required.
6. Double-click **start.bat**. It creates a virtual environment, installs requirements and starts the bot. You can also run the commands below from the project terminal.
7. In Discord, run `/jollyadmin status`, then `/jollyadmin panel`. Start playing with `/play` or `/guess`.

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe tools/check_setup.py
.venv\Scripts\python.exe main.py
```

No API key for an AI service, paid API, model download or database server is needed. Internet access is needed to install the dependencies and connect to Discord.

On Linux/macOS, use `bash start.sh`, or create a venv with `python3 -m venv .venv` and use `.venv/bin/python` for the commands above.

Set `GUILD_ID` for immediate server-scoped command updates. Leaving it at `0` uses global application commands, which Discord can take time to propagate. If slash commands are missing, check the authorization scopes, the server ID, **Use Application Commands** permissions, and startup sync errors. Keep the scope consistent between launches to avoid duplicate global/server command registrations.

## Member commands

| Command | What it does |
| --- | --- |
| `/play` | Today's panel, clues, deadline and private play buttons |
| `/guess` | Private guessing form; `/guess word:...` submits directly |
| `/hint` | All hints currently available to everyone |
| `/jollyscore` | Your private totals and today's complete guess history |
| `/share` | Copyable color card containing no guessed words or answer |
| `/yesterday` | Most recent finished puzzle's answer |
| `/leaderboard` | Christmas board after December 25 unlocks |
| `/leaderboard file:true` | Full final board as a CSV, including every participant |
| `/jollyhelp` | Full rules |
| `/jolly` | A festive line; choose classified elf memo for secrets or random jolly image for a picture |
| `/jollyart` | Tree, snowman, gift or sleigh made from text |

Public panels have five buttons: **Make a guess**, **My progress**, **Hints**, **Share card**, and **How to play**. They keep working after restarts. The buttons always open the current day's game. A form left open across midnight is rejected rather than charging a guess to the next day.

Original casual interactions remain, including `jolly`, `merry christmas`, `ho ho ho`, `rudolph`, `jolly update`, `!generatejolly` and `!generatejollyimage`. Try `jolly secret`, `elf radio`, `cookie audit`, `sudo jolly` or `!jollyart`. Prefix `?` to a supported text interaction to request a DM instead. Text replies have a per-member/channel cooldown. Automatic reactions to ordinary chat are off by default and are never added to unrelated messages in the game channel.

**Chat is not a guess input.** Even typing `!guess snowflake` only gives instructions to use the private form; it never scores. A word matching an old response trigger inside the private form goes directly to the guessing engine, with no chat trigger checks. Bare `help` is an exact chat trigger, so ordinary sentences containing “helpful” do not summon the bot.

## Host controls

All `/jollyadmin` subcommands enforce **Manage Server** in the code as well as Discord's default command permissions. Replies are private.

| Command | What it does |
| --- | --- |
| `/jollyadmin panel` | Publish/refresh the official panel in the configured channel |
| `/jollyadmin status` | Season, local clock, game phase, pause state and channels |
| `/jollyadmin pause` | Stop new guesses, keeping all saved progress |
| `/jollyadmin resume` | Resume without resetting anyone's guesses |
| `/jollyadmin preview day:1 word:...` | **Contains spoilers.** Inspect a day's answer and test heat without recording anything |
| `/jollyadmin export` | Full final CSV after December 25 |

Pausing does not extend the calendar or stop shared hint unlocks. No command can force an early public leaderboard reveal. Final ranks use points descending, solves descending, then fewer total guesses. Identical records share a rank. The user ID only keeps tied rows in a stable display order.

## Save data and upgrading

New game data lives in **`runtime/jolly.sqlite3`**, separate from the original JSON chat scores. SQLite transactions enforce the guess limit even when several submissions arrive together. Interaction IDs make duplicate Discord deliveries idempotent. Committed progress survives restarts, even if sending the response fails afterward; use **My progress** before resubmitting when that happens.

Keep the `runtime` directory on persistent disk when deploying. Restarting with a different working directory does not move your database: relative paths resolve from this project. Do not start a second copy using a different database for the same Discord server.

Back up while the bot is running with:

```powershell
.venv\Scripts\python.exe tools/backup.py
```

This uses SQLite's backup API to include committed data safely. It writes a new timestamped copy under `runtime/backups/`. To restore, stop the bot, preserve the current database and its `-wal`/`-shm` sidecars separately, put the backup at the configured database path with no stale sidecars, then restart.

The archive preserves the uploaded bot's original Python files, event JSON, original score JSON and `old_versions` under **`archive/legacy_before_guessathon/`**. They are never imported by the active bot. The original pictures are kept in `images/`; a missing `33.jpg` reference has been corrected to the real `33.jpeg`. Editor files and bytecode caches are excluded.

The supplied upload named `giphy.gif` actually contains a single PNG frame. It is preserved as `archive/provided_giphy.gif` and correctly named `images/user_celebration.png`. Correct guesses use the included **48-frame `images/guessathon_win.gif`** instead. `tools/build_animation.py` can regenerate the success card.

## Scheduler behavior

The scheduler checks the explicit Central-time season every minute. It publishes today's panel immediately on startup during the event, skips missed daily posts instead of flooding a backlog, and edits the existing panel as hints unlock. Daily deadlines are enforced by the game clock even if the scheduled post is delayed.

On or after December 25 it posts the final board plus the full CSV once. If the bot was offline at midnight, the reveal is posted after it returns. Nothing can be posted while the bot is offline. On reconnect, there is no repeated startup greeting or new scheduler task.

Announcement IDs are saved. A marker in the embed footer can reconcile a message sent immediately before a crash by searching the latest 100 channel messages. Run one process and keep Read Message History enabled; the send-to-Discord/save-to-disk boundary cannot be a perfectly atomic transaction. If more than 100 messages bury an unrecorded post, a duplicate can be possible after a crash. Member points and guess limits remain transactional.

## Heat engine and the answer pack

**Do not publish `data/puzzles.json` or `tools/build_season_data.py` in your Discord server: they contain all 15 answers.** The bot host can inspect answers, as with any locally hosted puzzle pack. Player commands never list future answers or provide answer autocomplete.

JollyHeat is a custom local library: exact normalized aliases, **470 hand-tuned associations** for the 15 targets, **980 vocabulary entries across 43 connected semantic groups** (894 distinct terms), plural lookup, discounted phrase matching and conservative typo similarity. All members see the same deterministic mapping. Semantic neighbors such as “sock” → stocking and “ballet” → nutcracker can be hot even when their letters are different.

The 1–100% value is a **closeness meter**, not a probability or a statistically calibrated percentile across the English language. This focused offline engine does not understand every possible English synonym; an unmapped word can score cold. Host preview makes the mapping inspectable. No model learns from players or changes scores mid-season.

Season rules and the semantic pack are fingerprinted. After a real attempt exists, edits that would change the game cause startup to stop rather than silently rescore existing players. Restore the original files if that happens. Prepare any tuning **before the event**, using preview and the tests. A future year needs a new event ID, dates, and preferably a fresh answer pack; the 2026 event does not silently repeat in 2027. `tools/build_season_data.py` reproduces the bundled pack and should not be run to change an active game.

## Verification

```powershell
.venv\Scripts\python.exe -m unittest discover -v
.venv\Scripts\python.exe tools/check_setup.py
```

The automated checks exercise scoring, all answers and associations, concurrency, duplicates, cooldowns, restarts, storage integrity, backups, privacy, stale forms, permission checks, hint timing, sealed standings, spoiler checks and missed announcements. They run with temporary databases and mocked Discord interactions, never with the live bot token.

The package has not been logged into your Discord server here. After starting it, use `/jollyadmin status` and `/jollyadmin preview` for a no-score live check. Real server permissions, installation scopes and Discord's animated-image playback settings are verified on your server; reduced-motion or animation settings can stop GIF autoplay for an individual member.

Implementation references: [discord.py interactions](https://discordpy.readthedocs.io/en/stable/interactions/api.html), [persistent component views](https://discordpy.readthedocs.io/en/stable/interactions/api.html#discord.ui.View.is_persistent), [background task loops](https://discordpy.readthedocs.io/en/stable/ext/tasks/index.html), [SQLite backup API](https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.backup).
