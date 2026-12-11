import { createHash } from "node:crypto";
import event from "../data/event.json" with { type: "json" };
import puzzles from "../data/puzzles.json" with { type: "json" };
import lexicon from "../data/semantic_lexicon.json" with { type: "json" };
import feedback from "../data/heat_messages.json" with { type: "json" };
import phrases from "../data/jolly_phrases.json" with { type: "json" };
import fun from "../data/fun.json" with { type: "json" };
import previousFingerprints from "../data/compatible_fingerprints.json" with { type: "json" };

export const pack={event,puzzles,lexicon,feedback,phrases,fun};
export const DEFAULT_CHANNEL="1395104693847326941";
export const fingerprint=createHash("sha256").update(JSON.stringify({event,puzzles,lexicon,engine:"jollyheat-js-1"})).digest("hex");
export const compatibleFingerprint=(value)=>value===fingerprint||previousFingerprints.includes(value);
const dateMs=(date)=>Date.parse(`${date}T00:00:00Z`);
export class GameError extends Error{constructor(code,message){super(message);this.name="GameError";this.code=code;}}
export function requireId(value,label){if(typeof value!=="string"||!/^\d{17,20}$/.test(value))throw new Error(`Set ${label} to the Discord ID, as text.`);return value;}
export function config(env=process.env){
  const site=(env.PUBLIC_SITE_URL||env.URL||"").replace(/\/$/,"");
  if(site&&new URL(site).protocol!=="https:")throw new Error("PUBLIC_SITE_URL must use HTTPS.");
  if(!env.DISCORD_TOKEN||env.DISCORD_TOKEN==="YOUR_BOT_TOKEN_HERE")throw new Error("Set DISCORD_TOKEN in Netlify environment variables.");
  return {token:env.DISCORD_TOKEN,applicationId:requireId(env.DISCORD_APPLICATION_ID,"DISCORD_APPLICATION_ID"),guildId:requireId(env.GUILD_ID,"GUILD_ID"),
    gameChannel:requireId(env.GAME_CHANNEL_ID||DEFAULT_CHANNEL,"GAME_CHANNEL_ID"),announcementChannel:requireId(env.ANNOUNCEMENT_CHANNEL_ID||DEFAULT_CHANNEL,"ANNOUNCEMENT_CHANNEL_ID"),
    restrict:String(env.RESTRICT_GAME_TO_CHANNEL||"false").toLowerCase()==="true",schedule:String(env.SCHEDULE_ENABLED||"true").toLowerCase()!=="false",
    cooldown:Math.max(0,Number(env.GUESS_COOLDOWN_SECONDS||"2")),storeName:env.BLOB_STORE_NAME||"jolly-guessathon",site,correctGuessMedia:env.CORRECT_GUESS_MEDIA_URL||""};
}
export function localParts(now=new Date()){
  const pieces=new Intl.DateTimeFormat("en-CA",{timeZone:event.timezone,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"}).formatToParts(now);
  const p=Object.fromEntries(pieces.filter((x)=>x.type!=="literal").map((x)=>[x.type,x.value]));
  return {date:`${p.year}-${p.month}-${p.day}`,hour:Number(p.hour),minute:Number(p.minute),second:Number(p.second)};
}
export function midnight(date){const target=dateMs(date);let guess=target;for(let i=0;i<3;i++){const p=localParts(new Date(guess));guess+=target-(dateMs(p.date)+(p.hour*3600+p.minute*60+p.second)*1000);}return new Date(guess);}
export const revealAt=()=>midnight(event.reveal_date);
export const revealed=(now=new Date())=>now>=revealAt();
export function assertPack(){
  if(event.guesses_per_round!==5||puzzles.length!==100||event.word_count!==100)throw new Error("Require 100 words and five guesses per round.");
  if(Object.keys(feedback).length!==100||new Set(Object.values(feedback)).size!==100)throw new Error("Require 100 distinct heat responses.");
  for(let i=1;i<=100;i++)if(!feedback[i])throw new Error("Missing heat response.");
  for(const [i,p]of puzzles.entries()){
    if(p.day!==i+1)throw new Error("Word IDs must be stable and consecutive.");
    for(const heat of Object.values(p.neighbors))if(heat<1||heat>99)throw new Error("Only exact answers may get 100%.");
    for(const group of Object.keys(p.groups))if(!lexicon[group])throw new Error("Unknown word concept.");
  }
  for(const group of Object.values(lexicon))for(const related of group.related)if(!lexicon[related])throw new Error("Unknown semantic concept.");
  midnight(event.reveal_date);
}
assertPack();
