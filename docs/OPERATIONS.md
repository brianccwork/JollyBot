# Runtime operations

The original chat worker is `python main.py`. It uses the same Discord bot token to listen for ordinary Gateway message events. It never registers slash commands, writes game scores, or schedules old activities. Keep one instance running, with Message Content Intent enabled.

Netlify continues handling signed HTTP interactions and server-side game state. `/play` creates a fresh round immediately; `/guess` reopens the current round. Five guesses belong to a round, not a day. Hints are progressive and free, and no time of day unlock is used. A new `/play` request retires the previous round, so old forms cannot consume the new round's guesses.

The heat algorithm and word pack are unchanged. Points are awarded only for improvements to each word's best score. Replaying a word cannot multiply its points. Public standings still unlock on December 25, by command, with identical points/unique-word solves sharing rank. Practice guess counts do not break ties.

The same site-wide Netlify Blobs store is retained. The new round state uses a distinct `jolly-play-christmas-2026` prefix. The previous `christmas-2026` player records remain intact and are read/merged by per-word maxima. Old and new records for one member are combined without counting the same word twice. Do not change the Blobs store name or create another Netlify project during this update.

Strong reads plus ETag conditional writes serialize concurrent mutations. Missing ETags fail safely. Interaction receipts make retries idempotent. Existing request-signature verification and private deferred replies remain in place. If a webhook reply fails after a guess was saved, My progress reflects the committed guess; check it before resubmitting.

The production scheduled function checks every five minutes, but its only work is a single Christmas countdown post for the current Central date during December 1–25, 2026. It never posts a game invitation, daily word, clue, leaderboard, old Advent activity or holiday-event ping. It does not mention everyone. Publishing leases and footer markers deduplicate/reconcile posts. A message sent just before a crash can be reconciled in the last 100 channel messages; service boundaries do not provide an exactly-once transaction across Discord and Blobs. Member guesses/points remain protected by conditional writes.

The real `images/Tsq5.gif` is served from the existing Netlify site after `npm run build` copies it to public assets. Correct guesses include it alongside the existing animation. An optional HTTPS CORRECT_GUESS_MEDIA_URL can replace the secondary media URL without changing the word pack or scoring fingerprint.

Blobs can be inspected/downloaded from Netlify's Data & Storage dashboard. A raw public backup endpoint and destructive reset command are intentionally absent. The final CSV contains scores and Discord IDs, not private word history.

An optional Render worker/Dockerfile can keep the Python chat online without a local PC. It is separate from the existing Netlify project; the Render worker plan has its own cost and is not created by this package.
