# Restore the original Jolly Bot and keep /play

Your working Netlify site is **https://dainty-brigadeiros-d17499.netlify.app/**. Keep that same project, Discord application, token and server ID. This update adds the original-style chat worker beside the already working HTTP game.

## 1. Copy the update into your existing project

1. Stop any Python Jolly Bot process that is currently running.
2. Extract the ZIP and copy the contents of `JollyBot_Classic_With_Play` into your existing local JollyBot Git repository, accepting file overwrites.
3. Keep your existing `.git` directory and real `.env` file. The ZIP contains neither; its `.env.example` is only a template.
4. The update keeps the original `responses.py`, `data/jolly_phrases.json`, original images and saved legacy score JSON intact. It replaces the active root `main.py` with the restored message listener.

## 2. Update the same Netlify project

Commit and push the updated project to the branch already connected to your existing Netlify site. Let that **same project** redeploy. Its settings remain:

| Setting | Value |
| --- | --- |
| Build | `npm run build` |
| Publish directory | `public` |
| Functions | `netlify/functions` |
| Node version | `22` |
| Announcement/game channel | `1395104693847326941` |

Keep the existing Netlify environment variables and Blobs store name. Do not create a replacement Netlify project, clear Blobs, change the event ID, or change the word pack as part of this update. The migration reads the previous daily-game scores from the existing store and combines each word's best record once. Original records remain there.

After deployment, open:

```text
https://dainty-brigadeiros-d17499.netlify.app/.netlify/functions/health
```

Expect version `3.2.0`, `game_mode: "on_demand"` and `scheduled_posts: "christmas_countdown_only"`. Open the following to check the new animation:

```text
https://dainty-brigadeiros-d17499.netlify.app/assets/Tsq5.gif
```

The file is already included. The build copies `images/Tsq5.gif` into the published assets, so replacing it later and redeploying is enough.

## 3. Refresh the slash command descriptions once

In your existing project terminal, with your existing `.env`:

```powershell
npm.cmd ci
npm.cmd run register
```

This updates the commands to describe fresh rounds instead of daily play and adds `/lastgame`. It uses the same application/server IDs. You do not need to reset the token, reinvite a new bot, or change the Interactions Endpoint URL.

Leave that URL set to:

```text
https://dainty-brigadeiros-d17499.netlify.app/.netlify/functions/discord-interactions
```

## 4. Enable the old chat capabilities in Discord

1. Open https://discord.com/developers/applications and select the existing Jolly Bot application.
2. Open **Bot**.
3. Under **Privileged Gateway Intents**, enable **Message Content Intent** and save changes. This allows the Python listener to read `jolly`, `help`, and the original text commands. Server Members/Presence privileged intents are not required.
4. In Discord, give the bot role/member these permissions in the channels where it should interact:
   - View Channel
   - Send Messages
   - Read Message History
   - **Add Reactions**
   - Embed Links
   - Attach Files
5. For threads, also allow Send Messages in Threads.

The earlier slash-only invitation did not require Add Reactions, so check it explicitly. Channel permission overrides can deny a permission even when the server role allows it.

## 5. Start the original-style chat worker

Use the same local `.env` already used for registration. It needs your existing `DISCORD_TOKEN`, `GUILD_ID` and announcement channel. The extra chat settings have defaults, so you can start without adding new variables:

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

Alternatively, double-click **start-classic.bat**. If it creates a new `.env` from the template, fill in the existing token/server ID before running it again.

Once connected, it appears online and sends one startup greeting in `1395104693847326941`. A reconnect does not send another greeting. Test in Discord:

```text
jolly
🎄
rudolph
!generatejolly
help
```

Ordinary messages should receive a 🎄 reaction. Your original responses and image commands should work. Normal chat does not consume guesses or award game points.

Keeping this terminal/computer running keeps the chat worker running. Netlify continues serving `/play` even if this worker is stopped, but reactions and chat replies stop until the worker returns.

## 6. Optional: keep the chat online without your PC

Run `python main.py` on the always-on host you previously used for Jolly Bot, or create an always-on background worker. A Render configuration is included as an example; Render's worker plan is a separate paid hosting service, so review it before creating a service. This update itself does not create or subscribe to any hosting service.

For Render's dashboard:

1. Open https://dashboard.render.com/ and select **New → Background Worker**.
2. Connect the same private GitHub repository and correct branch.
3. Choose the **Python 3** runtime explicitly, since this repository also contains the Node/Netlify project.
4. Use the repository root (or the folder containing `main.py`) as Root Directory.
5. Set Build Command to `pip install -r requirements.txt`.
6. Set Start Command to `python main.py`.
7. Add `DISCORD_TOKEN` and `GUILD_ID` with the **same values** used in Netlify. Add `ANNOUNCEMENT_CHANNEL_ID=1395104693847326941`.
8. Keep one worker instance and deploy it.
9. Once it is connected, stop the local Python copy so the bot does not react/reply twice.

`render.yaml` supplies the same settings for a Blueprint deployment, and the Dockerfile is an alternative for another continuously running container host. This is a **background worker**, not a sleeping free web service or a scheduled function; it needs to keep the Discord connection open.

## 7. Test the on-demand game and countdown

In Discord:

```text
/jollyadmin status
/play
```

Status should say **on demand, five guesses per round**, with **Christmas countdown only** scheduled. `/play` starts a new private round. Click Make a guess, enter a word, and follow the hot/cold feedback. `/hint` immediately reveals another free clue. A win or five guesses ends the round and reveals the answer.

Use `/play` again on the same day: it starts another round immediately. `/guess` without a word reopens the current round instead. Text `!play` offers a game button from the original chat bot.

No one needs to wait for midnight, and the bot never announces a new puzzle automatically. `help` now explains the game and its availability.

For a no-score check of the original heat engine, a host can use:

```text
/jollyadmin preview day:1 word:holly
```

The `day` option name is retained for compatibility; it now selects a word profile number, not a calendar date. It reveals the answer privately and changes no scores.

To post today's countdown immediately, once:

```text
/jollyadmin countdown
```

Otherwise, the existing Netlify scheduled check posts it on the next five-minute run. It deduplicates to one countdown per Central date. There are no automatic game invitations, hints, leaderboards or mass mentions. `/jollyadmin panel` remains available only as a manual way to post a generic game invitation.

## Optional settings

| Setting | Default / effect |
| --- | --- |
| `REACT_TO_MESSAGES` | `true` — original 🎄 reactions |
| `STARTUP_GREETING` | `true` — one greeting per Python process start |
| `CHAT_COOLDOWN_SECONDS` | `0` — original immediate replies |
| `CHAT_CHANNEL_IDS` | Empty — interact in all accessible channels in GUILD_ID; otherwise comma-separated channel IDs |
| `RESTRICT_GAME_TO_CHANNEL` | `false` — game commands can work throughout the configured server |
| `SCHEDULE_ENABLED` | `true` in Netlify — run the Christmas countdown |
| `CORRECT_GUESS_MEDIA_URL` | Optional HTTPS GIF URL in Netlify; otherwise the included Tsq5.gif is used |

Changing a Netlify variable requires redeployment. Changing a Python-worker variable requires restarting that worker. The same token is intentionally used for both parts of the same Discord application.

## Common fixes

| Problem | Fix |
| --- | --- |
| `/play` works, but chat has no reactions | Start the Python worker; enable Message Content Intent and Add Reactions |
| Chat replies/reactions appear twice | Stop the extra Python process; run only one chat worker |
| Worker reports privileged intent error | Enable Message Content Intent on the existing application's Bot page |
| Token rejected after a reset | Update that token in both Netlify and the Python host, then redeploy/restart |
| Old daily-game posts continue | Confirm the same Netlify production project deployed version 3.2.0; check that no old bot process is running |
| Game says old form or previous round | Use `/guess` for the current round or `/play` for a new one; stale forms do not use guesses |
| Board points do not grow on a repeat win | Expected: your best score for that word was already credited; repeats cannot farm points |
| Advent command does not post an Advent gift | Expected: only normal chat features were restored; Advent stays archived |

For the service behavior behind this setup, see the official [Discord interactions](https://docs.discord.com/developers/interactions/receiving-and-responding), [Gateway events](https://docs.discord.com/developers/events/gateway-events), [discord.py intents](https://discordpy.readthedocs.io/en/stable/intents.html) and [Render background worker](https://render.com/docs/background-workers) documentation.
