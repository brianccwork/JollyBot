# Keep Jolly Bot online with Railway

Railway runs the persistent Python bot, so your computer can be off and no batch file needs to stay open. Your existing Netlify project continues storing game points, handling game buttons and posting the Christmas countdown.

This is the simplest upgrade from your working setup. Moving the entire backend away from Netlify would also require migrating its stored data and scheduler; this package does not do that.

Railway Hobby currently has a **$5/month minimum including $5 of usage**. Usage above that costs extra. Review the current [pricing](https://railway.com/pricing) before subscribing. A trial/free allowance can stop when credits run out; use an appropriate always-on plan for ongoing availability.

## 1. Update GitHub and Netlify first

Follow steps 1–3 of **[UPDATE_SETUP.md](UPDATE_SETUP.md)**: copy the new files into your existing repository, push them, let Netlify deploy version 3.3.0, and run command registration once.

Keep the existing Netlify site and environment variables. No database migration to Railway is needed.

## 2. Create the Railway service

1. Open https://railway.com/ and sign in with GitHub.
2. Create a **New Project**, then choose **Deploy from GitHub repo**.
3. Authorize access to **brianccwork/JollyBot** and select the correct branch.
4. Use the repository root containing **Dockerfile**, **railway.json**, **main.py** and **classic_bot.py**.
5. Railway detects the included Dockerfile. It installs Python dependencies and starts `python main.py`.
6. If the first deployment fails before variables are added, add the variables below and redeploy.

You do not need Docker installed on your PC. Railway builds the image remotely.

## 3. Add the worker variables

Open the service's **Variables** tab:

| Variable | Value |
| --- | --- |
| `DISCORD_TOKEN` | Same bot token already used by your Netlify project |
| `GUILD_ID` | Your Discord server ID; use the same value as Netlify |
| `GAME_SITE_URL` | `https://dainty-brigadeiros-d17499.netlify.app` |
| `ANNOUNCEMENT_CHANNEL_ID` | `1395104693847326941` |
| `REACT_TO_MESSAGES` | `true` |
| `STARTUP_GREETING` | `true`, or `false` to skip the startup message |
| `CHAT_COOLDOWN_SECONDS` | `0` |

Leave `CHAT_CHANNEL_IDS` unset for original reactions/replies throughout your configured server. Set it to `1395104693847326941` if you want all of the Python bot's chat features restricted to that channel instead.

The Python worker does not need DISCORD_APPLICATION_ID or DISCORD_PUBLIC_KEY; leave those existing variables in Netlify. Do not paste the token into code or chat.

## 4. Check service settings

- Use an always-on plan suitable for your usage; keep serverless/app sleeping off where the setting is available.
- Keep **one replica**.
- Keep the included **On Failure** restart policy.
- Leave the Start Command blank to use the Dockerfile's `python main.py`, or set that command explicitly.
- This is a background worker: **no public domain, PORT, HTTP healthcheck or cron schedule is needed**.
- Leave deployment overlap at its default zero; avoid running duplicate bot workers during a rollout.

No Railway database or volume is needed for this worker. The game uses the existing persistent Netlify Blobs store.

Railway's official references cover [services](https://docs.railway.com/services), [Dockerfiles](https://docs.railway.com/builds/dockerfiles), [configuration](https://docs.railway.com/config-as-code/reference) and [restart policies](https://docs.railway.com/deployments/restart-policy).

## 5. Stop the old worker, then deploy

Stop your local Python/batch window and any existing Render or other worker running this same bot. Then deploy/redeploy Railway.

Open the deployment logs. Look for:

```text
Jolly Bot connected as ... Public games start with !play.
```

Jolly Bot should appear online. Keep Message Content Intent enabled in Discord Developer Portal and the permissions listed in UPDATE_SETUP.md.

## 6. Test and turn off your PC

Send:

```text
jolly
help
!play
!guess holly
!guess
```

Confirm a 🎄 reaction, the classic reply, a public game, heat feedback, and the same round reopening with its remaining attempts. Then close your local terminal or turn off your PC. Railway continues running it.

New GitHub pushes can redeploy the connected services. Keep your token variables consistent across Railway and Netlify if you ever reset the token.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Railway says bot token rejected | DISCORD_TOKEN matches the current Developer Portal token |
| Privileged intent error | Enable Message Content Intent on the existing Discord application's Bot page |
| Railway is running, but no game reply | Netlify is deployed to 3.3.0; GAME_SITE_URL is the base site URL; token matches both hosts |
| Reactions or replies are duplicated | Only one Python worker is running |
| Service exited | Read deployment logs and check plan/credits; redeploy after correcting the issue |
| No port detected | Expected for a worker; do not configure an HTTP healthcheck |
| Game points missing | Keep the original Netlify site and BLOB_STORE_NAME; this worker does not create a replacement score store |
