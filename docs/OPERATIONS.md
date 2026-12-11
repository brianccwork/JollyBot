# Runtime operations

The persistent Python worker runs main.py on Railway, Render or another host. Keep one copy connected, with Message Content Intent enabled. It receives ordinary messages, adds original reactions, handles normal chat, and forwards prefix game commands to the existing Netlify backend. It does not schedule events or keep a local score database.

Member gameplay uses !play, !guess and the public panel. !guess without a word reopens an unfinished round without changing its target or attempts. Game commands are recognized before classic reply triggers, so a guess such as "help" cannot also invoke chat help.

The chat-game endpoint accepts only HMAC-SHA256 signed requests from the worker using the existing bot token. It checks the request body, freshness, exact string IDs, server and channel before changing a game. The same command message ID is reused on retries. Discord interaction endpoints keep exact-body Ed25519 verification. Correct member game interactions defer publicly; host controls and ownership denials remain private.

Public component IDs bind each control to its owner's Discord user ID and round UUID. Another user's click cannot open the owner's form or mutate the round. A stale form cannot spend attempts in a newer round. Submitted words and heat feedback are public; the modal input itself uses Discord's standard form UI.

The 100-word pool uses a shared per-server active-word registry with ETag conditional writes. It reserves a distinct target for each active member, supports up to 100 active rounds and releases a word only if the matching round finishes or is replaced. A paused round keeps its reservation. A start interrupted after reservation can be completed by !guess. An older paused round imported from version 3.2 keeps its target if available; if another active round holds it, the owner can resume later or choose a fresh round.

The original 15 word IDs and heat profiles remain stable. Known previous fingerprints in data/compatible_fingerprints.json permit migration to the expanded pack; unknown saved-rule hashes fail safely. Do not manually change answer IDs, scoring rules or fingerprints in production without another deliberate migration.

The same site-wide Netlify Blobs store and jolly-play-christmas-2026 prefix are retained. Previous christmas-2026 daily-game player records remain intact and merge by per-word maxima. A retry cannot double-credit a recorded guess, and repeats cannot farm points. The December 25 board is opened by a command rather than posted automatically.

Strong reads plus ETag conditional writes protect concurrent game updates. Missing ETags fail safely. Publication leases, command reply references and Discord nonce enforcement reduce duplicate messages. A lost send can be reconciled among the channel's latest 100 messages. Discord and storage do not share an atomic transaction; an extremely delayed retry after its message and nonce are no longer recoverable may still repost a reply. Scoring and attempt limits remain protected.

The scheduled function checks every five minutes and posts only the current Central date's Christmas countdown during December 1–25, 2026. Missed days are not backfilled. Its visible tracking footer is removed; stored message IDs and internal recovery handle deduplication. Today's existing countdown is updated in place when its saved content changes. Earlier historical messages are not bulk-edited.

The build copies images/Tsq5.gif and other media to public/assets. It does not copy answers or semantic data to the public website. Correct guesses use the included animation alongside the victory card. CORRECT_GUESS_MEDIA_URL can override the secondary GIF.

Use Netlify's storage dashboard for backups of the same site-wide store. Keep secrets in environment variables. The host-only final CSV exports board totals and exact string user IDs, with spreadsheet formula protection. No destructive reset command is included.
