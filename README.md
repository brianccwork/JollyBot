# Jolly Bot · Classic chat plus public guessing games

The original Jolly Bot replies, 🎄 reactions, pictures and secrets stay active. The optional guessing game starts with **`!play`**, uses **100 Christmas words**, and gives each member **five guesses and one free hint per round**. Play whenever you like. Use `!hint` or the Get a hint button for a descriptive clue. The hint does not consume a guess or change points; reopen with `!guess` to see it again. Only the Christmas countdown runs on a schedule.

Start with **[UPDATE_SETUP.md](UPDATE_SETUP.md)**. For hosting without your computer, follow **[DISCLOUD_SETUP.md](DISCLOUD_SETUP.md)**. Upload only the separate worker ZIP to Discloud.

| Command or message | What happens |
| --- | --- |
| Ordinary chat or an image | Original 🎄 reaction |
| `jolly`, festive emojis, `rudolph`, `ho ho ho` | Original chat responses |
| `help` | Classic commands and game instructions |
| `!generatejolly` / `!generatejollyimage` | Original Jolly Bot picture |
| `?rudolph`, `?jolly` | Original private DM reply |
| `jolly secret` / `!jollyart` | Secret messages and Christmas text art |
| `!play` | Fresh public game with a new word and five attempts |
| `!guess` | Reopen the unfinished game; keep its word and remaining attempts |
| `!guess your word` | Submit to your current game; Make a guess opens a form instead |
| `!jollyscore` / `!score` | Public view of your game progress |
| `!share` | Color card without the guessed words |
| `!lastgame` | Last completed round and answer |
| `!leaderboard` | Christmas board, unlocked December 25 |

Each game panel identifies its player. Everyone can watch, but another member cannot spend your attempts or restart your round. Different active players receive different target words. Up to 100 distinct words can be active simultaneously; completing or replacing a round frees its old word. Reopening a paused game does not start a new one.

The game does not listen to ordinary conversation as guesses. `!guess help`, `!guess jolly`, and words entered in the guess form go straight to the game. Saying those words normally still uses the classic chat responses.

The deterministic heat engine uses curated word associations, shared Christmas concepts, normalized word forms and spelling similarity. The pack has 1,489 curated associations and 100 distinct responses for 1–100% heat. Only the answer or an accepted alias earns 100%. There are no clues or clue buttons.

A correct guess displays **HOT HOT HOT! You got it!**, the animated victory card and the supplied **56-frame `images/Tsq5.gif`**. That real GIF is included.

Points count only for the game: best heat × 10, plus 500 for a solve. Your best result for each word counts once; improving it adds only the difference. Maximum: 1,500 per word, 150,000 across 100 words. Practice rounds do not multiply an existing word's score. Ordinary chat never spends attempts or earns board points.

Existing Netlify game points are merged by each word's maximum. The original 15 word IDs, answers and heat profiles remain stable. The recognized previous version's settings and saved rounds migrate to the new pack. Old daily-game records and legacy chat-score files remain preserved.

The Christmas board opens at midnight on December 25, 2026, in America/Chicago through `!leaderboard`. It is not posted automatically. The only scheduled message is one Christmas countdown per Central date, December 1–25, 2026, in **1395104693847326941**. Its tracking footer is removed, while duplicate protection remains internal.

| Where it runs | Responsibility |
| --- | --- |
| Existing Netlify project | Game API, public buttons, persistent points, images and Christmas countdown |
| Discloud, Railway, Render or another persistent Python worker | Message commands, original replies, reactions and online presence |

Both use the same Discord application and bot token. Discloud can run the worker while your PC is off; this package keeps the existing Netlify game backend. The worker disables unused history/member caches for the free 100 MB allocation. It is not a complete migration of storage and countdown away from Netlify.

Only the host management command group remains registered with Discord. Member game commands use the message prefixes above. Old seasonal activities stay archived. Original source backups remain under `archive/`; they are not executed.

Checks:

```powershell
npm.cmd ci
npm.cmd test
npm.cmd run check
npm.cmd run build
py -3 -m pip install -r requirements.txt
py -3 -m unittest discover -s tests_classic -v
```

See [TESTING.md](TESTING.md) for scope and limits.
