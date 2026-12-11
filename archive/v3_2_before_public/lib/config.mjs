import { createHash } from "node:crypto";
import event from "../data/event.json" with { type: "json" };
import puzzles from "../data/puzzles.json" with { type: "json" };
import lexicon from "../data/semantic_lexicon.json" with { type: "json" };
import feedback from "../data/heat_messages.json" with { type: "json" };
import phrases from "../data/jolly_phrases.json" with { type: "json" };
import fun from "../data/fun.json" with { type: "json" };

export const pack = { event, puzzles, lexicon, feedback, phrases, fun };
export const DEFAULT_CHANNEL = "1395104693847326941";
export const fingerprint = createHash("sha256").update(JSON.stringify({ event, puzzles, lexicon, engine: "jollyheat-js-1" })).digest("hex");
const DAY = 86400000;
const dateMs = (date) => Date.parse(`${date}T00:00:00Z`);

export class GameError extends Error {
  constructor(code, message) { super(message); this.name = "GameError"; this.code = code; }
}

export function requireId(value, label) {
  if (typeof value !== "string" || !/^\d{17,20}$/.test(value)) throw new Error(`Set ${label} to the Discord ID, as text.`);
  return value;
}

export function config(env = process.env) {
  const site = (env.PUBLIC_SITE_URL || env.URL || "").replace(/\/$/, "");
  if (site && new URL(site).protocol !== "https:") throw new Error("PUBLIC_SITE_URL must use HTTPS.");
  if (!env.DISCORD_TOKEN || env.DISCORD_TOKEN === "YOUR_BOT_TOKEN_HERE") throw new Error("Set DISCORD_TOKEN in Netlify environment variables.");
  return {
    token: env.DISCORD_TOKEN,
    applicationId: requireId(env.DISCORD_APPLICATION_ID, "DISCORD_APPLICATION_ID"),
    guildId: requireId(env.GUILD_ID, "GUILD_ID"),
    gameChannel: requireId(env.GAME_CHANNEL_ID || DEFAULT_CHANNEL, "GAME_CHANNEL_ID"),
    announcementChannel: requireId(env.ANNOUNCEMENT_CHANNEL_ID || DEFAULT_CHANNEL, "ANNOUNCEMENT_CHANNEL_ID"),
    restrict: String(env.RESTRICT_GAME_TO_CHANNEL || "false").toLowerCase() === "true",
    schedule: String(env.SCHEDULE_ENABLED || "true").toLowerCase() !== "false",
    cooldown: Math.max(0, Number(env.GUESS_COOLDOWN_SECONDS || "2")),
    storeName: env.BLOB_STORE_NAME || "jolly-guessathon", site,
    correctGuessMedia: env.CORRECT_GUESS_MEDIA_URL || "",
  };
}

export function localParts(now = new Date()) {
  const pieces = new Intl.DateTimeFormat("en-CA", {
    timeZone: event.timezone, year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23",
  }).formatToParts(now);
  const values = Object.fromEntries(pieces.filter((p) => p.type !== "literal").map((p) => [p.type, p.value]));
  return { date: `${values.year}-${values.month}-${values.day}`, hour: Number(values.hour), minute: Number(values.minute), second: Number(values.second) };
}

export function dateFor(day) {
  if (!Number.isInteger(day) || day < 1 || day > event.days) throw new GameError("day", "Choose a puzzle day from 1 to 15.");
  return new Date(dateMs(event.start_date) + (day - 1) * DAY).toISOString().slice(0, 10);
}

export function midnight(date) {
  const target = dateMs(date);
  let guess = target;
  for (let i = 0; i < 3; i++) {
    const p = localParts(new Date(guess));
    const represented = dateMs(p.date) + (p.hour * 3600 + p.minute * 60 + p.second) * 1000;
    guess += target - represented;
  }
  return new Date(guess);
}

export const revealAt = () => midnight(event.reveal_date);
export const revealed = (now = new Date()) => now >= revealAt();
export function currentDay(now = new Date()) {
  const index = Math.round((dateMs(localParts(now).date) - dateMs(event.start_date)) / DAY);
  return index >= 0 && index < event.days ? index + 1 : null;
}
export function activeDay(now = new Date()) {
  const day = currentDay(now);
  if (day) return day;
  if (localParts(now).date < event.start_date) throw new GameError("not_started", `The Guessathon opens ${event.start_date} at midnight ${event.timezone}.`);
  throw new GameError("closed", "The daily games have closed. The final board opens December 25!");
}
export function dayEnd(day) { return midnight(new Date(dateMs(dateFor(day)) + DAY).toISOString().slice(0,10)); }
export function hints(now = new Date()) {
  const p = puzzles[activeDay(now) - 1];
  return p.hints.slice(0, event.hint_hours.filter((hour) => localParts(now).hour >= hour).length);
}
export function assertPack() {
  if (event.days !== 15 || event.guesses_per_day !== 5 || puzzles.length !== 15) throw new Error("Require 15 puzzles and five daily guesses.");
  if (dateMs(event.reveal_date) - dateMs(event.start_date) !== 15 * DAY || !event.reveal_date.endsWith("-12-25")) throw new Error("The 15 games must finish immediately before Christmas Day.");
  if (JSON.stringify(event.hint_hours) !== "[0,8,16]") throw new Error("Hints must unlock at 00:00, 08:00 and 16:00.");
  if (Object.keys(feedback).length !== 100 || new Set(Object.values(feedback)).size !== 100) throw new Error("Require 100 unique heat messages.");
  for (let i = 1; i <= 100; i++) if (!feedback[String(i)]) throw new Error("Missing heat message.");
  for (const [i,p] of puzzles.entries()) {
    if (p.day !== i + 1 || p.hints.length !== 3) throw new Error("Puzzle order or hints are invalid.");
    for (const heat of Object.values(p.neighbors)) if (heat < 1 || heat > 99) throw new Error("Only accepted answers can receive 100%.");
    for (const group of Object.keys(p.groups)) if (!lexicon[group]) throw new Error("Unknown puzzle concept.");
  }
  for (const group of Object.values(lexicon)) for (const related of group.related) if (!lexicon[related]) throw new Error("Unknown graph concept.");
  midnight(event.start_date);
}
assertPack();
