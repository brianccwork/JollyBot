# Install the public Jolly Bot update

This is version **3.3.1**. Keep your existing Discord application, token, server ID and Netlify project:

https://dainty-brigadeiros-d17499.netlify.app/

## 1. Replace the project files

1. Extract the ZIP.
2. Copy the contents of its **JollyBot_Discloud_Project** folder into your existing JollyBot repository, accepting overwrites.
3. Keep your real local `.env` and existing Git repository.
4. Commit and push the changes to the branch connected to the existing Netlify site.

The update includes the original chat bot, 100-word game, real Tsq5.gif, Railway configuration, tests and older source backups.

## 2. Let the same Netlify site redeploy

Keep these settings:

| Setting | Value |
| --- | --- |
| Build | `npm run build` |
| Publish | `public` |
| Functions | `netlify/functions` |
| Node | `22` |
| Announcement channel | `1395104693847326941` |
| Game channel | `1395104693847326941` |

Keep the current token, application ID, public key, GUILD_ID and Blobs store name. Reusing the same site/store retains points. Do not clear Blobs.

Check:

https://dainty-brigadeiros-d17499.netlify.app/.netlify/functions/health

It should show version **3.3.1**, `visibility: "public"`, `word_count: 100` and `scheduled_posts: "christmas_countdown_only"`. Health confirms configuration; the Discord tests below verify permissions and the worker.

The animation should load here:

https://dainty-brigadeiros-d17499.netlify.app/assets/Tsq5.gif

## 3. Refresh Discord commands once

From the updated project folder, using your existing `.env`:

```powershell
npm.cmd ci
npm.cmd run register
```

This removes the old member slash commands and retains host controls. Members now use **!play** and **!guess**. If Discord still shows an old entry, reload Discord after registration finishes.

Keep the existing Interactions Endpoint URL:

```text
https://dainty-brigadeiros-d17499.netlify.app/.netlify/functions/discord-interactions
```

Buttons and submitted guess forms still use that endpoint. No new Discord application or bot invitation is needed.

## 4. Run one persistent worker

Use **[DISCLOUD_SETUP.md](DISCLOUD_SETUP.md)** to keep Jolly Bot online without your computer or a batch file. Upload the separate worker ZIP; discloud.config selects Python 3.12 and main.py.

The worker needs the same `DISCORD_TOKEN` and `GUILD_ID` as Netlify, plus:

```text
GAME_SITE_URL=https://dainty-brigadeiros-d17499.netlify.app
ANNOUNCEMENT_CHANNEL_ID=1395104693847326941
```

If you keep your existing Render worker instead, deploy the updated Python files there and set the same values. A local `python main.py` or optional start-classic.bat also works while your computer stays on.

Only run one Python worker. Stop the old local or hosted copy before starting the new one to avoid duplicate replies.

## 5. Check Discord permissions

In https://discord.com/developers/applications select the existing application, open **Bot**, enable **Message Content Intent** and save.

In your server, allow the bot:

- View Channel
- Send Messages
- Read Message History
- Add Reactions
- Embed Links
- Attach Files
- Send Messages in Threads, if using threads

Check the gambling channel's overrides as well as the bot's role. A muted channel is fine.

## 6. Try the updated flow

In Discord, send:

```text
help
!play
!guess holly
!guess
!jollyscore
```

The help list has the !guess instructions indented beneath !play. !play creates a public panel. A valid !guess word spends one attempt and posts heat publicly. **!guess alone reopens that same game**, with four attempts remaining after one guess. You can also reopen it after a worker restart.

Try another Discord account clicking the first player's Make a guess or Play again button. It should be denied without changing the first player's attempts. That member can use !play to get a different active word.

Normal chat such as `jolly`, `rudolph`, emojis and image commands should still work and receive 🎄 reactions. Chat does not enter a game or earn points.

Starting !play again replaces your unfinished round with a fresh word and five guesses. It does not delete earned points. Completing five guesses or solving reveals the answer; a win also shows both GIFs.

## 7. Check the countdown

A host can post or update today's countdown with:

```text
/jollyadmin countdown
```

The next scheduled check also handles it automatically, once per Central date. The visible tracking footer is gone. If today's old countdown is still present, this command updates it. Older historical messages are not bulk-edited.

No game, answer, board or mass mention is scheduled. Host controls remain under `/jollyadmin`; they are separate from member gameplay.

## Optional settings

| Variable | Where | Effect |
| --- | --- | --- |
| `GAME_SITE_URL` | Python host | Existing HTTPS Netlify site, without a path |
| `REACT_TO_MESSAGES` | Python host | `true` enables original 🎄 reactions |
| `STARTUP_GREETING` | Python host | `true` sends one greeting per process start; set `false` to suppress it |
| `CHAT_CHANNEL_IDS` | Python host | Empty means all accessible channels in the configured server; otherwise comma-separated IDs |
| `CHAT_COOLDOWN_SECONDS` | Python host | `0` keeps original immediate replies |
| `RESTRICT_GAME_TO_CHANNEL` | Netlify | `true` limits games to GAME_CHANNEL_ID; default `false` |
| `SCHEDULE_ENABLED` | Netlify | `true` enables the Christmas countdown |
| `CORRECT_GUESS_MEDIA_URL` | Netlify | Optional direct HTTPS GIF; otherwise use included Tsq5.gif |
| `BLOB_STORE_NAME` | Netlify | Keep your current value to retain existing data |

Restart/redeploy the relevant host after changing its variables. Keep bot tokens in host variables, not GitHub.

## Common fixes

| Problem | Fix |
| --- | --- |
| Countdown works but bot is offline | Start the persistent Python worker on Railway or your existing worker host |
| No reply to !play | Verify the worker is running and Message Content Intent is enabled |
| Workshop cannot confirm a command | Deploy version 3.3.1 to Netlify; verify GAME_SITE_URL and matching tokens in both hosts; use !guess to reopen saved progress |
| Chat or reactions appear twice | Stop the extra Python worker |
| No 🎄 reactions | Enable REACT_TO_MESSAGES and check Add Reactions plus Read Message History |
| Old game button does not work | Use !guess to reopen with the new owner-bound controls |
| An old paused word is already active for another member | Use !guess later to retain it, or !play for a new word; existing points stay intact |
| No free target words | All 100 are active; a completed or replaced round frees a word |
| Points do not increase on a repeat win | Your best score for that word already counts |
| Board is sealed | It opens December 25; !jollyscore shows your own progress now |

Local checks and simulated Discord tests passed; live deployment and account permissions must be verified after you install it.
