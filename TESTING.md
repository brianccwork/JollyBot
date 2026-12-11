# Verification · Jolly Bot 3.3.1

**111 automated checks passed: 77 Node tests and 34 Python chat-worker tests.**

The Node suite covers all 100 answers and aliases, 1,489 curated associations, 100 distinct feedback responses, normalization, spelling/semantic closeness, five-guess limits, repeated rounds, point caps, legacy-score import, previous-version fingerprint migration, paused-round recovery, interrupted starts, concurrent attempts, distinct active words, owner protection, stale forms and idempotent delivery.

HTTP checks verify exact-body Discord signatures, HMAC-signed prefix commands, timestamp expiry, string snowflakes, server/channel restrictions, public game acknowledgements, private host controls, retired member commands, no-score host previews, both correct-guess GIFs, command registration cleanup and safe CSV exports.

Countdown checks cover Central dates, one post per date, concurrent publishers, crash recovery, removal of an existing tracking footer, no missed-day backlog and no automatic game or board announcements.

The Python suite covers original response wording, normal and image-only message reactions, original images, private question-prefix replies, blocked DMs, loop prevention, server/channel scope, permissions, public prefix routing, !guess resume behavior, separation of chat trigger words from game guesses, nested help bullets, the signed API request, archived Advent behavior and one greeting per connection cycle. The legacy score JSON remains unchanged after each chat test.

The Node suite also passed on Node 22, the configured Netlify runtime. Netlify's own function packager prepared all five API v2 functions for nodejs22.x: chat-game, discord-interactions, discord-worker-background, health and season-schedule. The background flag and five-minute countdown schedule were detected correctly.

The build copied 39 media assets while keeping answer and semantic data outside public/. The requested GIF is included as an actual animated file.

Run from the project folder:

```powershell
npm.cmd ci
npm.cmd test
npm.cmd run check
npm.cmd run build
py -3 -m pip install -r requirements.txt
py -3 -m unittest discover -s tests_classic -v
```

Storage and Discord calls are mocked in automated tests. No live bot login, message post, score change, command registration or deployment was performed while preparing this package. A live Railway or Docker deployment was not run here. Confirm worker login, Discord permissions and real replies after installation using UPDATE_SETUP.md and RAILWAY_SETUP.md.

The Discloud revision also exercises the Python HTTP client against a local signed Node game endpoint. The 20,000-message / 40-image stress run peaked near 37 MB RSS, and the complete Python suite near 42 MB. These are process measurements rather than a guarantee of the provider's container accounting. Live Discloud deployment remains to be verified. Read-only production checks found Netlify version 3.2.0 and a missing chat-game route; deploy the included matching backend first.
