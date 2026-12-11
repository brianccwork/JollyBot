# 3.3.1 · Discloud worker support

- Added a flat worker ZIP for Discloud's free 100 MB bot allocation.
- Pinned Python dependencies and selected Python 3.12.
- Disabled unused message/member caches and unrelated Gateway events.
- Added a read-only package/backend preflight and HTTP integration test.
- Retained the existing public game, classic chat and Netlify score store.
- Added Discloud setup steps and explained the required backend update from 3.2.0.

# 3.3.0 · Public games with prefix commands

- !play starts a public round; !guess reopens it or submits an attached word.
- Indented the !guess help bullets beneath !play.
- Expanded to 100 Christmas words and 1,489 curated hot/cold associations.
- Removed clues and clue controls from active gameplay.
- Bound public controls to the player and kept active target words distinct.
- Preserved existing scores and supported migration of previous saved rounds.
- Removed the countdown's visible tracking footer while retaining internal duplicate protection.
- Kept original chat, reactions, pictures, secrets, text art and the supplied victory GIF.
- Added Railway worker configuration and a walkthrough for running without a local batch file.
- Retired old member slash commands; retained private host management controls.
- Kept only the Christmas countdown scheduled.

Previous versions are preserved in archive/.
