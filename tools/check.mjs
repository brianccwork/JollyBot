import { readFile } from "node:fs/promises";
import { assertPack, pack, DEFAULT_CHANNEL, midnight, revealAt } from "../lib/config.mjs";
import { commands } from "../lib/commands.mjs";
import { evaluate } from "../lib/heat.mjs";

assertPack();
for (const p of pack.puzzles) {
  if (!evaluate(p.day,p.answer).solved) throw new Error("Puzzle answer failed validation.");
  for (const alias of p.aliases) if (!evaluate(p.day,alias).solved) throw new Error("Puzzle alias failed validation.");
}
const gif=await readFile(new URL("../images/guessathon_win.gif",import.meta.url));
if (gif.subarray(0,3).toString()!=="GIF") throw new Error("Victory image is not a GIF.");
console.log(`Node ${process.versions.node} · Netlify build validation passed`);
console.log(`Channel preset: ${DEFAULT_CHANNEL}`);
console.log(`Season: ${pack.event.start_date} to ${pack.event.reveal_date} · ${pack.event.timezone}`);
console.log(`Opening UTC: ${midnight(pack.event.start_date).toISOString()} · reveal UTC: ${revealAt().toISOString()}`);
console.log(`${pack.puzzles.length} puzzles · ${Object.keys(pack.feedback).length} responses · ${commands.length} slash command groups`);
console.log("No Discord login or score writes were performed. Netlify health and /jollyadmin status verify live setup.");
