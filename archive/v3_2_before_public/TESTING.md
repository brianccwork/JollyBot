# Verification — Classic chat plus on-demand play

**92 checks passed: 66 Node tests and 26 Python chat-worker tests.**

The Node checks cover the unchanged 15-word heat pack and all 470 associations, 100 feedback lines, normalization, five guesses per round, multiple games per day, availability outside December, immediate hints, stale forms, concurrent submissions, idempotent delivery, repeat-play point caps, legacy-score import without double counting, saved state across instances, role/server/channel checks, signed requests, private responses, both victory media URLs, countdown-only scheduled content, daily countdown deduplication, crash recovery and safe exports.

The Python checks cover original wording/personality, the original phrase list, reactions to ordinary and image-only messages, both image commands, old `?` DM behavior, blocked DMs, bot/webhook loop prevention, server/channel scope, reaction permission failures, optional settings, game buttons routed to Netlify, no text-guess submission, archived Advent behavior, new help text, secrets, text art and a greeting sent only once on reconnect. The saved legacy score JSON is checked unchanged after every chat test.

Original `responses.py`, `data_loader.py`, phrase data, saved legacy score JSON, the word pack and the heat engine were compared byte-for-byte with the user's uploaded ZIP. The 50 original source/data/image files were also checked against the initial archive. The new correct-guess animation was checked as an actual 56-frame GIF; the uploaded still preview is preserved in the archive.

The Node suite also passed on Node 22. Netlify's own function packager successfully prepared all four Functions for nodejs22.x / API v2, including the background worker and the scheduled countdown function. `npm run build` copied 39 assets while keeping the answer pack outside the public website directory.

Run:

```powershell
npm.cmd ci
npm.cmd test
npm.cmd run build
py -3 -m pip install -r requirements.txt
py -3 -m unittest discover -s tests_classic -v
```

Tests use temporary/mock storage and mocked Discord calls. They do not log in to the live bot or change live scores. Check the real worker, permissions and redeployed site with the steps in UPDATE_SETUP.md.
