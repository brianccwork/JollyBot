# Jolly Bot on Discloud · setup and checked results

Use Discloud for the persistent Python bot and keep the same Netlify site for game storage, public game buttons, GIFs and the Christmas countdown. Your PC does not need to stay on.

Checked December 11, 2026. Discloud's Free plan provides one bot with 100 MB RAM. This update uses Python 3.12 and disables unused message/member caches and unrelated Discord events to keep memory low. Original chat, reactions, images, secrets and game behavior remain.

## The blocker found on your live site

Your public Netlify health endpoint currently reports **3.2.0**. The chat-game endpoint returned **HTTP 404**. That older backend cannot handle the new public !play message command.

Update the same Netlify project before relying on the Discloud worker. No new Netlify site, Discord application, token or score store is needed.

## 1. Update Netlify first

1. Download and extract **JollyBot_Discloud_Project.zip**.
2. Open its **JollyBot_Discloud_Project** folder. Copy its contents into your existing local JollyBot GitHub repository, accepting overwrites.
3. Keep your existing real .env and Git repository.
4. Commit and push to the branch connected to your current Netlify project.
5. Let that same site redeploy.

Keep the existing Netlify environment variables, event ID and BLOB_STORE_NAME. Your previous game points remain in the same store.

Netlify settings stay:

| Setting | Value |
| --- | --- |
| Build command | npm run build |
| Publish directory | public |
| Functions | netlify/functions |
| Node | 22 |
| Countdown/game channel | 1395104693847326941 |

Open:

https://dainty-brigadeiros-d17499.netlify.app/.netlify/functions/health

Expect **version 3.3.1**, **visibility: public**, **word_count: 100**, and **configured: true**.

From your updated project folder, using your existing local .env, refresh command registration once:

```powershell
npm.cmd ci
npm.cmd run register
```

This retires old member slash commands. Member gameplay uses !play and !guess. Host management controls remain separate.

Keep the Discord application's Interactions Endpoint URL:

```text
https://dainty-brigadeiros-d17499.netlify.app/.netlify/functions/discord-interactions
```

## 2. Upload the smaller worker ZIP to Discloud

Use **JollyBot_Discloud_Upload.zip** for Discloud. It already has main.py, requirements.txt and discloud.config directly at the ZIP root. Upload it as supplied; do not wrap it in an extra folder.

1. Open https://discloud.com/ and log in.
2. Go to **Applications**.
3. Click **+ Upload**, then select **Upload ZIP**.
4. Choose **JollyBot_Discloud_Upload.zip**.
5. Keep the Free/100 MB bot allocation. The included configuration is:

```ini
NAME=Jolly Bot
TYPE=bot
MAIN=main.py
RAM=100
VERSION=3.12
```

The platform installs the included Python dependencies. No Node runtime, web service, domain, port or database is required on Discloud. The upload contains the Python worker and its classic images; the game backend remains on Netlify.

If the first start stops before secrets are configured, add the variables in the next step and start it again.

## 3. Add your secrets in the Discloud dashboard

Open the application's **Variables** tab and add:

| Name | Value |
| --- | --- |
| DISCORD_TOKEN | The same current bot token used by your Netlify project |
| GUILD_ID | The same Discord server ID used by Netlify |
| GAME_SITE_URL | https://dainty-brigadeiros-d17499.netlify.app |
| ANNOUNCEMENT_CHANNEL_ID | 1395104693847326941 |
| REACT_TO_MESSAGES | true |
| STARTUP_GREETING | false |
| CHAT_COOLDOWN_SECONDS | 0 |

Leave CHAT_CHANNEL_IDS unset to keep normal chat/reactions in all accessible channels of your configured server. Set it to 1395104693847326941 only if you want all worker chat features restricted there.

You do not need DISCORD_APPLICATION_ID or DISCORD_PUBLIC_KEY on the worker; keep those in Netlify.

Use Discloud's application variables for production secrets. An .env.example is included only as a reference. The ZIP contains no actual credentials. Restart the application after changing variables.

## 4. Stop the old copy and start Discloud

Stop any local Jolly Bot/batch process and any Railway or Render copy of this Python worker. Run one copy to avoid duplicate replies.

Start or restart the Discloud application. In its logs, look for:

```text
Jolly Bot connected as ... Public games start with !play.
```

Jolly Bot should appear online.

In the existing Discord application, enable **Message Content Intent** under Bot. Allow these server/channel permissions:

- View Channel
- Send Messages
- Read Message History
- Add Reactions
- Embed Links
- Attach Files
- Send Messages in Threads, if you use threads

Your muted gambling channel is fine. Check its permission overrides as well as the role permissions.

## 5. Test in Discord

Send these one at a time:

```text
jolly
help
!generatejolly
!play
!guess holly
!guess
!jollyscore
```

Confirm:

- Original chat replies, images and tree reactions still work.
- Help indents the !guess instructions under !play.
- !play posts a public game panel.
- A valid !guess word posts public heat and uses one attempt.
- !guess alone reopens the same word with its remaining guesses.
- Another member cannot use your round's controls; their !play starts their own round.
- Solving or using five attempts reveals the answer; a solve also displays the requested GIF.
- Starting another game retains already-earned board points.

All games remain on demand, with 100 Christmas words and five guesses per round. There are no clues. Only the Christmas countdown is scheduled; its internal tracking footer is removed.

After a little real play, check the application's memory graph in Discloud. Local measurements leave headroom, but your server's actual workload and the host's memory accounting can differ.

## 6. If something fails

| Symptom | Fix |
| --- | --- |
| No reply to !play; workshop cannot confirm | Confirm Netlify deployed 3.3.1, GAME_SITE_URL is exact, and both hosts use the same token |
| Backend health still says 3.2.0 | Update the existing GitHub branch and Netlify production project before testing the new worker |
| Token rejected | Use the current Developer Portal bot token in both hosts |
| Privileged intent error | Enable Message Content Intent |
| No tree reactions | Check Add Reactions, Read Message History and channel overrides |
| Duplicate replies | Stop every extra Python worker |
| Missing module during startup | Keep requirements.txt at the ZIP root and check the installation logs |
| Exceeds 100 MB live | Check the memory graph and logs; stop duplicate workers. A larger plan may be needed if actual usage exceeds the free limit |
| Worker crashed and stayed stopped | Discloud's automatic restart option is paid; inspect the logs, fix the cause and restart the app |

The free plan is suitable to try this worker within its resource limits. It does not guarantee uninterrupted operation or paid crash-restart features. Normal Discord connection recovery remains handled by discord.py.

## What was checked

- 77 backend tests passed.
- 34 Python tests passed, including a real local HTTP exchange between the Python command handler and the signed Node game endpoint.
- Local message/image stress test: 20,000 parsed messages and 40 image replies, about 37 MB peak process RSS.
- Full Python test run: about 42 MB peak process RSS.
- Dependency installation on Python 3.12 succeeded.
- Original personality, images and game data were retained.
- ZIP structure and offline package checks passed.

These are local simulations and read-only checks, not a live Discloud deployment. No real Discord messages, account settings or scores were changed.

For an optional read-only check after installing Python dependencies:

```powershell
py -3 check_discloud.py
```

It checks local package files and the Netlify health/chat routes. It never logs in or submits a guess. The backend check will fail until the old 3.2.0 site is updated.

Official references:

- Plans: https://discloud.com/plans
- Python versions: https://docs.discloud.com/en/configurations/discloud.config/versions
- Configuration: https://docs.discloud.com/en/configurations/discloud.config
- Uploading: https://docs.discloud.com/en/deployment-methods/dashboard.md
- Variables: https://docs.discloud.com/en/platform-features/environment-variables.md
