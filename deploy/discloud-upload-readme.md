# Jolly Bot · Discloud upload

This ZIP contains the Python message worker only. main.py, discloud.config and requirements.txt are directly at the ZIP root.

Upload it as supplied through Discloud Applications > + Upload > Upload ZIP. Use the Free 100 MB bot allocation and the included Python 3.12 configuration.

Add your existing DISCORD_TOKEN and GUILD_ID through Application > Variables. Set GAME_SITE_URL=https://dainty-brigadeiros-d17499.netlify.app and ANNOUNCEMENT_CHANNEL_ID=1395104693847326941. Stop any other Python copy, then restart this app.

First deploy the matching public game backend (version 3.3.1) to your SAME existing Netlify site. The game store and Christmas countdown remain there. At verification time, your site still reported 3.2.0 and its chat-game route was missing.

Run one worker. Enable Message Content Intent and the bot's channel permissions. Normal chat, images and reactions remain; !play starts a public game, !guess reopens it, and !guess your word submits.

The complete setup guide is supplied separately. An .env.example is included only as reference; there are no real credentials in this ZIP.

Local Python checks passed. Local memory tests peaked around 37 MB for 20,000 simulated messages / 40 images, and around 42 MB for the test suite. Check Discloud's live memory graph after installation. No live Discloud deployment was performed.

Discloud's free plan does not include paid automatic crash restart. discord.py handles normal connection recovery; if the process crashes, inspect logs and restart the application.
