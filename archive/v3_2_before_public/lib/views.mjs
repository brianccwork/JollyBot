import { pack, revealAt } from "./config.mjs";
import { totals } from "./repository.mjs";

const GREEN=0x218c62,GOLD=0xf3c969,BLUE=0x72b7d2,RED=0xdb4747;
export const mentions={parse:[]};
export const safe=(value,max=80)=>String(value).slice(0,max).replace(/[\r\n]/g," ").replace(/([\\`*_\[\]~|>])/g,"\\$1").replaceAll("@","@\u200b");
export const stamp=(date,style="R")=>`<t:${Math.floor(date.getTime()/1000)}:${style}>`;
const field=(name,value,inline=false)=>({name,value,inline});
export function privateCallback(data) {return {type:4,data:{...data,flags:64,allowed_mentions:mentions}};}
export function buttons(round=null) {
  const playable=round&&!round.closed;
  const items=[
    [playable?"Make a guess":round?"Play again":"Start a game",playable?`jolly:guess:r:${round.id}`:"jolly:play:v3","🌡️",3],
    ["My progress","jolly:progress:v2","🧦",2],
    ["Hints",round?`jolly:hints:r:${round.id}`:"jolly:hints:v2","🔎",2],
    ["Share card","jolly:share:v2","🎨",2],
    ["How to play","jolly:rules:v2","📜",2],
  ];
  return [{type:1,components:items.map(([label,custom_id,emoji,style])=>({type:2,label,style,custom_id,emoji:{name:emoji}}))}];
}
export function guessModal(roundId) {
  return {type:9,data:{custom_id:`jolly:guess:r:${roundId}`,title:"Jolly Guessathon · Your guess",components:[{
    type:18,label:"Your Christmas word or short phrase",description:"Five guesses per round. Your words and results stay private.",
    component:{type:4,custom_id:"word",style:1,min_length:2,max_length:64,required:true,placeholder:"One guess only. Follow the heat!"},
  }]}};
}
export function rulesEmbed() {
  return {title:"🎄 JOLLY GUESSATHON · PLAY WHENEVER",color:GREEN,
    description:"Use **`/play`** to start a fresh Christmas word game whenever you want. **Five guesses per round. No daily limit or date lock.**",
    fields:[
      field("Play privately","Open `/play`, click Make a guess, and enter one word or short phrase. `/guess word:...` also submits to your current round. `/play` again starts a new round."),
      field("Follow the heat","1–100% closeness and 100 festive responses. An exact word or accepted alias earns 100% and the victory GIFs. The answer is revealed when you solve it or use all five guesses."),
      field("Hints","The first hint is shown immediately. `/hint` reveals the next hint, up to three. Hints cost no guesses and never wait for a time of day."),
      field("Points without farming","Best heat × 10, plus 500 for a solve. Your best result per word counts once; improving it adds only the difference. Replaying is welcome, but repeats do not multiply board points."),
      field("Original Jolly Bot","Say `jolly`, `help`, use festive emojis, or try `!generatejolly`. Chat and reactions never spend guesses or add game points."),
      field("Christmas board",`Your own points are always private in My progress. Public standings unlock ${stamp(revealAt(),"F")}. There are no automatic game announcements.`),
    ],footer:{text:"Play anytime · Only the Christmas countdown is scheduled"}};
}
export function panelEmbed(round) {
  if(!round)return {title:"🎄 Fancy a guessing game?",color:GREEN,description:"Use **`/play`** or Start a game for a fresh word and five guesses. Play whenever you like; there are no daily game announcements."};
  const puzzle=pack.puzzles[round.puzzleId-1];
  return {title:`🎄 Jolly Guessathon · Round ${round.number}`,color:GOLD,
    description:round.closed?`This game is complete. The word was **${puzzle.answer.toUpperCase()}**.\nUse **Play again** or /play whenever you want another word.`:"A Christmas mystery is waiting. You have **five guesses in this round**. Click Make a guess and follow the heat!",
    fields:[field(`🔎 Hints · ${round.hintCount}/3`,puzzle.hints.slice(0,round.hintCount).map((h,i)=>`**${i+1}.** ${h}`).join("\n")),
      field("Guesses used",`${round.guesses.length}/5`,true),field("Best heat",`${round.bestHeat}%`,true)],
    footer:{text:"Your private round · /play starts another game · /guess opens the current one"}};
}
export function receiptEmbed(receipt,settings) {
  const r=receipt,filled=Math.round(r.heat/10),tile=r.heat>=80?"🟥":r.heat>=60?"🟧":r.heat>=40?"🟨":"🟦";
  const fields=[field("Best this round",`**${r.bestHeat}%** · ${r.roundPoints.toLocaleString("en-US")} round points`,true),
    field("Added to your board",`**+${r.delta.toLocaleString("en-US")}**\nBest record for this word: ${r.points.toLocaleString("en-US")}`,true)];
  if(r.previousHeat!==null){const delta=r.heat-r.previousHeat;fields.unshift(field("Thermometer trend",delta>0?`Warmer by ${delta}% 🔥`:delta<0?`Colder by ${-delta}% ❄️`:"Same heat as your last guess ↔️"));}
  if(r.solved||r.attempts===5)fields.push(field("Round finished",`The word was **${pack.puzzles[r.puzzleId-1].answer.toUpperCase()}**.\nUse **Play again** or /play for another game. No need to wait until tomorrow!`));
  else fields.push(field("Guesses left",`**${5-r.attempts}/5** in this round. Use Hints if you need a clue.`));
  if(!r.solved&&r.heat>=90)fields.push(field("So close","The exact word or an accepted alias is still needed. A typo can be hot without being correct."));
  const embed={title:r.solved?"🔥 HOT HOT HOT! You got it!":`🌡️ ${r.heat}% · Guess ${r.attempts}/5`,color:r.solved?GREEN:r.heat>=80?RED:BLUE,
    description:`**Your guess:** ${safe(r.guess,64)}\n${tile.repeat(filled)}${"⬛".repeat(10-filled)} **${r.heat}%**\n\n${r.feedback}`,fields,
    footer:{text:`Round ${r.number} · Best result per word counts · No daily game limit`}};
  if(r.solved&&settings.site)embed.image={url:`${settings.site}/assets/guessathon_win.gif`};
  return embed;
}
export function receiptEmbeds(receipt,settings) {
  const embeds=[receiptEmbed(receipt,settings)];
  const media=settings.correctGuessMedia||(settings.site?`${settings.site}/assets/Tsq5.gif`:"");
  if(receipt.solved&&/^https:\/\//i.test(media))embeds.push({title:"🎉 Now THAT is jolly!",color:GREEN,image:{url:media}});
  return embeds;
}
export function progressEmbed(player) {
  const sum=totals(player),fields=[];
  if(player.active){const r=player.active;fields.push(field(`Current game · Round ${r.number}`,r.guesses.length?r.guesses.map((g,i)=>`**${i+1}.** ${safe(g.guess,64)} · **${g.heat}%** ${g.solved?"🌟":""}`).join("\n"):"No guesses yet. Click Make a guess to play."));fields.push(field("Round status",r.closed?"Finished. Use /play for a new game.":`${5-r.guesses.length} guesses remaining · ${r.hintCount}/3 hints shown`));}
  return {title:"🧦 Your Jolly game progress",color:GREEN,description:`**${sum.points.toLocaleString("en-US")}** board points · **${sum.solves}** words solved · **${sum.rounds}** rounds started`,fields,
    footer:{text:"Previous Guessathon points are retained · Chat/reactions earn zero game points"}};
}
export function shareCard(player) {
  const r=player.active;
  if(!r)return "🎄 Jolly Guessathon\nUse /play whenever you want a fresh guessing game.";
  const square=(heat)=>heat===100?"🌟":heat>=80?"🟥":heat>=60?"🟧":heat>=40?"🟨":"🟦";
  return `🎄 Jolly Guessathon · Round ${r.number}\n${r.guesses.map((g)=>square(g.heat)).join(" ")||"No guesses yet."}\n${r.guesses.length}/5 guesses · best ${r.bestHeat}%\nNo words, no spoilers. Play anytime with /play.`;
}
export function lastGameEmbed(player) {
  const r=[...player.history,player.active].filter((x)=>x?.closed).at(-1);
  return r?{title:`📁 Finished game · Round ${r.number}`,color:GREEN,description:`The word was **${pack.puzzles[r.puzzleId-1].answer.toUpperCase()}**.\nBest heat: ${r.bestHeat}% · ${r.guesses.length}/5 guesses\nUse /play for another round whenever you want.`}:
    {title:"📁 Your last completed game",color:BLUE,description:"No finished game yet. Use /play to start one."};
}
export function boardEmbed(rows) {
  return {title:"🏆 THE JOLLY CHRISTMAS BOARD",color:GOLD,description:rows.length?rows.slice(0,20).map((r)=>`**${r.rank}. ${safe(r.name,45)}** · **${r.points.toLocaleString("en-US")}** pts · ${r.solves} words solved`).join("\n"):"No game points yet. Use /play whenever you want a game.",
    footer:{text:"Best result per word counts · Identical points and solves share rank · CSV includes everyone"}};
}
export function boardCsv(rows) {
  const cell=(value)=>{let text=String(value);if(/^[=+\-@\t\r\n]/.test(text))text="'"+text;return '"'+text.replaceAll('"','""')+'"';};
  return "\uFEFFrank,discord_user_id,display_name,points,words_solved,total_guesses,rounds_started\r\n"+rows.map((r)=>[r.rank,r.user,r.name,r.points,r.solves,r.attempts,r.rounds].map(cell).join(",")).join("\r\n");
}
