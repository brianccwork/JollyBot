import { pack, currentDay, activeDay, localParts, dateFor, dayEnd, hints, midnight, revealAt, revealed } from "./config.mjs";
import { totals } from "./repository.mjs";

const GREEN=0x218c62,GOLD=0xf3c969,BLUE=0x72b7d2,RED=0xdb4747;
export const mentions={parse:[]};
export const safe=(value,max=80)=>String(value).slice(0,max).replace(/[\r\n]/g," ").replace(/([\\`*_\[\]~|>])/g,"\\$1").replaceAll("@","@\u200b");
export const stamp=(date,style="R")=>`<t:${Math.floor(date.getTime()/1000)}:${style}>`;
const field=(name,value,inline=false)=>({name,value,inline});
export function privateCallback(data) { return {type:4,data:{...data,flags:64,allowed_mentions:mentions}}; }
export function buttons() {
  const items=[["Make a guess","guess","🌡️",3],["My progress","progress","🧦",2],["Hints","hints","🔎",2],["Share card","share","🎨",2],["How to play","rules","📜",2]];
  return [{type:1,components:items.map(([label,id,emoji,style])=>({type:2,label,style,custom_id:`jolly:${id}:v2`,emoji:{name:emoji}}))}];
}
export function guessModal(day) {
  return {type:9,data:{custom_id:`jolly:guess:${pack.event.event_id}:${day}`,title:`Christmas Guessathon · Day ${day}/15`,components:[{
    type:18,label:"Your Christmas word or short phrase",description:"Five accepted guesses per day. One word or a short phrase.",
    component:{type:4,custom_id:"word",style:1,min_length:2,max_length:64,required:true,placeholder:"One guess only. Five guesses per day."},
  }]}};
}
export function rulesEmbed() {
  return {title:"🎄 CHRISTMAS COUNTDOWN GUESSATHON",color:GREEN,description:"**15 Christmas words. Five guesses per member each day. One final board.**\nDecember 10–24, 2026 · America/Chicago",fields:[
    field("Play privately","Use `/play`, `/guess`, or **Make a guess**. Words, heat and personal scores are visible only to you. Ordinary chat never counts."),
    field("Follow the heat","1–100% closeness and 100 festive responses. Only the exact word or an accepted alias gets 100% and the victory animation."),
    field("Points","Best daily heat × **10**, plus **500** for a solve. Maximum **1,500/day**, **22,500/season**. Worse guesses never reduce points. Duplicate/malformed guesses are free."),
    field("Shared hints","One at 00:00, another at 08:00 and a third at 16:00 Central. No cost. Unused guesses do not carry over."),
    field("The Christmas board","Public ranks unlock **December 25 at 00:00 Central**. Ties use solves, then fewer guesses; identical records share rank."),
  ],footer:{text:"Classic Jolly Bot + Guessathon · Chat, reactions and fun commands never award game points"}};
}
export function panelEmbed(now=new Date(),paused=false) {
  const day=currentDay(now);
  if (!day) return {title:"🎄 Christmas Countdown Guessathon",color:BLUE,description:revealed(now)?"The daily games have finished. Use `/leaderboard` for the Christmas Day results!":`Fifteen mysteries begin ${stamp(midnight(pack.event.start_date),"F")}.\nFive private guesses per member, per day.`};
  return {title:`🎄 CHRISTMAS COUNTDOWN GUESSATHON · DAY ${day}/15`,color:GOLD,
    description:`**${pack.puzzles[day-1].title}**\nA secret Christmas word is waiting. Follow the heat to **100%**.\n${paused?"⏸️ Temporarily paused by the host.":"Five private guesses per member today. Make them count."}`,
    fields:[field(`🔎 Shared hints · ${hints(now).length}/3 unlocked`,hints(now).map((h,i)=>`**${i+1}.** ${h}`).join("\n")),
      field("⏳ Today's word closes",`${stamp(dayEnd(day),"F")}\n${stamp(dayEnd(day))}`,true),
      field("🎁 Christmas Day reveal",`${stamp(revealAt(),"F")}\nThe public board stays sealed until then.`,true)],
    footer:{text:`${pack.event.event_id} · Buttons open the current day's game · ${pack.event.timezone}`}};
}
export function receiptEmbed(receipt,settings) {
  const r=receipt,filled=Math.round(r.heat/10),tile=r.heat>=80?"🟥":r.heat>=60?"🟧":r.heat>=40?"🟨":"🟦";
  const fields=[field("Best today",`**${r.bestHeat}%** · **${r.points.toLocaleString("en-US")} points**\n+${r.delta.toLocaleString("en-US")} from this guess`,true),
    field("Guesses left",r.solved?"Solved! See you tomorrow. 🌟":`**${5-r.attempts}/5**\nFresh guesses at midnight.`,true)];
  if (r.previousHeat!==null) {
    const diff=r.heat-r.previousHeat;
    fields.unshift(field("Thermometer trend",diff>0?`Warmer by ${diff}% 🔥`:diff<0?`Colder by ${-diff}% ❄️`:"Same heat as your last guess ↔️"));
  }
  if (!r.solved&&r.heat>=90) fields.push(field("So close","The exact word or an accepted alias is still needed. A typo can be hot without being correct."));
  if (r.attempts===5&&!r.solved) fields.push(field("Day complete","Your best heat is saved. The closed answer appears in `/yesterday` after midnight."));
  if (r.solved&&[1,5].includes(r.attempts)) fields.push(field("Workshop badge",r.attempts===1?"🎯 First-guess magic! Santa would like to borrow your intuition.":"🛷 Last-chance miracle! Landed it on the final runner."));
  const embed={title:r.solved?"🔥 HOT HOT HOT! You got it!":`🌡️ ${r.heat}% · Guess ${r.attempts}/5`,color:r.solved?GREEN:r.heat>=80?RED:BLUE,
    description:`**Your guess:** ${safe(r.guess,64)}\n${tile.repeat(filled)}${"⬛".repeat(10-filled)} **${r.heat}%**\n\n${r.feedback}`,
    fields,footer:{text:`Day ${r.day}/15 · Private result · Public board opens December 25`}};
  if (r.solved&&settings.site) embed.image={url:`${settings.site}/assets/guessathon_win.gif`};
  return embed;
}
export function receiptEmbeds(receipt,settings) {
  const embeds=[receiptEmbed(receipt,settings)];
  const media=settings.correctGuessMedia || (settings.site?`${settings.site}/assets/Tsq5.gif`:"");
  if (receipt.solved&&/^https:\/\//i.test(media)) {
    embeds.push({title:"🎉 Now THAT is jolly!",color:GREEN,image:{url:media}});
  }
  return embeds;
}
export function progressEmbed(player,now=new Date()) {
  const sum=totals(player),day=currentDay(now),fields=[];
  if (day) {
    const record=player.days[day];
    fields.push(field(`Day ${day} · ${record?.guesses.length||0}/5 used`,record?record.guesses.map((g,i)=>`**${i+1}.** ${safe(g.guess,64)} · **${g.heat}%** ${g.solved?"🌟":""}`).join("\n"):"Five guesses are waiting for you."));
    if (record) fields.push(field("Best today",`${record.bestHeat}% · ${record.points.toLocaleString("en-US")} points`,true));
    fields.push(field("Resets",stamp(dayEnd(day),"F")));
  }
  return {title:"🧦 Your private Jolly progress",color:GREEN,
    description:`**${sum.points.toLocaleString("en-US")}** season points · **${sum.solves}** solves · **${sum.days}/15** days played`,fields,
    footer:{text:"Only Guessathon games add points. Other players' scores stay sealed until Christmas."}};
}
export function shareCard(player,now=new Date()) {
  const day=currentDay(now)||Math.max(0,...Object.keys(player.days).map(Number));
  if (!day) return "🎄 Christmas Countdown Guessathon\nNo guesses yet. Use `/play` to get started.";
  const record=player.days[day];
  const square=(heat)=>heat===100?"🌟":heat>=80?"🟥":heat>=60?"🟧":heat>=40?"🟨":"🟦";
  return `🎄 Christmas Countdown Guessathon · Day ${day}/15\n${record?record.guesses.map((g)=>square(g.heat)).join(" "):"No guesses yet."}\n${record?.guesses.length||0}/5 guesses · best ${record?.bestHeat||0}% · ${record?.points||0} points\nNo words, no spoilers. Just festive heat.`;
}
export function yesterdayEmbed(now=new Date()) {
  const elapsed=Math.round((Date.parse(localParts(now).date)-Date.parse(pack.event.start_date))/86400000),day=Math.min(elapsed,15);
  if (day<1) return {title:"📁 Yesterday's case file",color:BLUE,description:"The first puzzle is still a mystery. Finished answers appear here after midnight."};
  const p=pack.puzzles[day-1];
  return {title:`📁 Closed case · Day ${day}/15`,color:GREEN,description:`The word was **${p.answer.toUpperCase()}**.\n${dateFor(day)} · This game is closed.\n${p.hints[2]}`};
}
export function boardEmbed(rows) {
  return {title:"🏆 THE JOLLY CHRISTMAS BOARD",color:GOLD,description:"🎄 Merry Christmas! The Guessathon vault is open.\n"+(rows.length?rows.slice(0,20).map((r)=>`**${r.rank}. ${safe(r.name,45)}** · **${r.points.toLocaleString("en-US")}** pts · ${r.solves} solves · ${r.attempts} guesses`).join("\n"):"No games were played this season. There is still plenty of jolly to go around."),
    footer:{text:`${pack.event.event_id} · Top 20 shown · Full CSV includes everyone · Equal records share rank`}};
}
export function boardCsv(rows) {
  const cell=(value)=>{let text=String(value);if (/^[=+\-@\t\r\n]/.test(text)) text="'"+text;return '"'+text.replaceAll('"','""')+'"';};
  return "\uFEFFrank,discord_user_id,display_name,points,solves,guesses,days_played\r\n"+rows.map((r)=>[r.rank,r.user,r.name,r.points,r.solves,r.attempts,r.days].map(cell).join(",")).join("\r\n");
}
