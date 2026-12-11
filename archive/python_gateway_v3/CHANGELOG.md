# 3.0.0 — Christmas Countdown Guessathon

- Archived the original Advent activity, holiday announcements, daily random-image schedule, chat-point scoring, previous scoreboard and older source versions.
- Added 15 prewritten daily Christmas puzzles, five daily guesses per member, 100 fixed heat responses and an offline semantic engine.
- Added private forms and slash commands, persistent public play buttons, exact-alias wins, heat trends, best-guess scoring and a solve bonus.
- Added timed shared hints, a closed-case answer reveal, private history, spoiler-free share cards, secrets and four kinds of text art.
- Added a genuine 48-frame victory animation, preserving the supplied still image separately.
- Added a sealed Christmas Day board, full CSV export, deterministic tie rules and automatic catch-up after downtime.
- Replaced JSON score writes with transactional SQLite, per-season/guild/user isolation, repeat-interaction protection, concurrent guess-limit checks and a consistent backup tool.
- Added host permissions, pause/resume, no-score puzzle preview, rule fingerprints, safe mentions and CSV formula neutralization.
- Preserved casual Jolly Bot interactions without game points. Restricted trigger checks to exact phrases; chat never calls the game submission path.
- Fixed image discovery, including the original missing 33.jpg reference, working-directory-dependent paths and repeated startup scheduling.
- Included Windows/Linux launchers, an example configuration, read-only preflight, implementation notes and an automated offline test suite.
