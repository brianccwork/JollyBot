# 3.2.0 — Classic Jolly Bot restored, on-demand game added

- Restored the original chat responses, phrase list, festive emoji replies, original image commands, private `?` replies and 🎄 message reactions.
- Added the Python chat worker while keeping the same Discord application and Netlify HTTP game endpoint.
- Changed `/play` to start a fresh private round whenever requested: five guesses per round, multiple rounds per day, no calendar gate.
- Added `/guess` to reopen the current round and immediate, free progressive hints. Old-round forms cannot consume current-round attempts.
- Removed automatic game panels, time-gated clues and daily guess resets.
- Made the Christmas countdown the only scheduled post, with daily deduplication in Central time.
- Retained game-only scoring, changed repeat play to best result per word to prevent farming, and read/merged prior Netlify game points without deleting old records.
- Retained the December 25 public-board unlock as a command; it is no longer posted automatically.
- Included the real 56-frame Tsq5.gif and display it alongside the existing victory animation on correct answers.
- Updated normal `help`, slash help, commands, setup notes and the landing page to explain play-anytime availability.
- Kept old Advent/holiday activities archived as requested.
- Included local launchers, an optional Render background-worker definition, a Dockerfile and upgrade steps for the existing working deployment.
