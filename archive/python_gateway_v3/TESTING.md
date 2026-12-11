# Verification record

Environment: Python 3.12.16, discord.py 2.7.1, python-dotenv 1.2.2, Pillow 12.3.0 and tzdata 2026.6.

**75 automated tests passed** with `python -m unittest discover -v`.

| Area | Verified behavior |
| --- | --- |
| Answer pack | All 15 answers and their aliases solve; all 470 curated neighbors retain their configured non-winning heat |
| Semantics | Concept graph matches unlike spellings; plural lookup; typo heat never becomes a false solve; deterministic output |
| Input | No lists, mentions, URLs, numbers or oversized guesses; case, accents, articles and hyphens normalized |
| Daily rules | Five guesses, no carryover, duplicates free, invalid guesses free, exact solves end the day |
| Points | Best heat only, no loss from worse guesses, one solve bonus, 22,500-point season maximum |
| Concurrency | Twenty simultaneous attempts record exactly five; simultaneous duplicate words record once |
| Durability | Restarts, pause/resume, rule fingerprints, SQLite integrity and consistent backup |
| Time | Central midnight, UTC conversion, opening and closing boundaries, stale forms, no annual auto-repeat |
| Privacy | Ephemeral guesses, private history, no answer autocomplete, spoiler-free cards, no raw chat scoring |
| Permissions | DMs and other guilds blocked; preview requires Manage Server; no early reveal override |
| Scheduler | Daily post deduplication, updated hints, skipped backlogs, crash-marker reconciliation, retry after errors, delayed final reveal |
| Discord interface | Commands serialize, buttons are persistent, form limits valid, image is attached on a solve |
| Output | Real looping 48-frame GIF, CSV formula names neutralized, public panels do not contain today's answer |

`tools/check_setup.py` passed from outside the project directory, confirming project-relative resource loading. The pack contains 100 different response lines, 43 semantic groups with 980 entries (894 distinct terms), and 36 preserved original image files.

All 50 relevant original source/data/image files were checked byte-for-byte against the uploaded ZIP. The separately uploaded image was also preserved exactly. The delivered package excludes environment secrets, live databases, editor metadata and bytecode caches.

Tests use temporary databases and mocked Discord interactions. No bot login or live server message was sent during verification. Run `/jollyadmin status`, `/jollyadmin panel` and a private no-score preview after starting the bot to verify your actual installation and channel permissions.
