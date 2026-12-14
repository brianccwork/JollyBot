import { pack, revealAt } from "./config.mjs";
import { totals } from "./repository.mjs";

const GREEN=0x218c62,GOLD=0xf3c969,BLUE=0x72b7d2,RED=0xdb4747;
export const mentions={parse:[]};
export const safe=(value,max=80)=>String(value??"").slice(0,max).replace(/[\r\n]/g," ").replace(/([\\`*_\[\]~|>])/g,"\\$1").replaceAll("@","@\u200b");
export const stamp=(date,style="R")=>"<t:"+Math.floor(date.getTime()/1000)+":"+style+">";
const field=(name,value,inline=false)=>({name,value,inline});
export const privateCallback=(data)=>({type:4,data:{...data,flags:64,allowed_mentions:mentions}});
export const publicCallback=(data)=>({type:4,data:{...data,flags:0,allowed_mentions:mentions}});
export const ownedId=(action,round)=>"jolly:"+action+":r:"+round.ownerId+":"+round.id;
export function buttons(round=null){
  if(!round?.ownerId)return [];
  const items=[
    [round.closed?"Play again":"Make a guess",ownedId(round.closed?"again":"guess",round),"🌡️",3],
    ["Progress",ownedId("progress",round),"🧦",2],
    ["Share card",ownedId("share",round),"🎨",2],
    ["How to play","jolly:rules:v3","📜",2],
  ];
  if(!round.closed&&!round.hintUsed)items.splice(1,0,["Get a hint",ownedId("hint",round),"💡",2]);
  return [{type:1,components:items.map(([label,custom_id,emoji,style])=>({type:2,label,style,custom_id,emoji:{name:emoji}}))}];
}
export function guessModal(ownerId,roundId){
  return {type:9,data:{custom_id:"jolly:guess:r:"+ownerId+":"+roundId,title:"Jolly Guessathon · Your guess",components:[{
    type:18,label:"Your Christmas word or short phrase",description:"Five guesses per round. Submitted words and results are public.",
    component:{type:4,custom_id:"word",style:1,min_length:2,max_length:64,required:true,placeholder:"One guess only. Follow the heat!"},
  }]}};
}
export function rulesEmbed(){
  return {title:"🎄 JOLLY GUESSATHON · PLAY WHENEVER",color:GREEN,
    description:"Type **\`!play\`** for a fresh game from **100 Christmas words**. **Five guesses and one free hint per round. Play whenever you like.**",
    fields:[
      field("Your commands","- \`!play\` starts a fresh game.\n  - \`!guess\` reopens your paused game with the same word and remaining guesses.\n  - \`!guess your word\` submits a guess. You can also use Make a guess.\n- `!hint` or Get a hint reveals one free clue per round."),
      field("Public games","Your game and submitted guesses appear in the channel. Only you can use your game's controls. Active players get different words. Ordinary conversation never uses an attempt."),
      field("Follow the heat","Every valid guess gets 1–100% closeness and a festive response. The exact word or an accepted alias earns 100% and the celebration GIFs. The answer appears when you solve it or finish five guesses."),
      field("Game points","Best heat × 10, plus 500 for a solve. Only your best result for each word counts; an improvement adds the difference. Use !jollyscore to see your progress."),
      field("Original Jolly Bot","Say jolly or help, send festive emojis, or use !generatejolly. Chat and reactions never add game points."),
      field("Christmas board","Standings open "+stamp(revealAt(),"F")+" with !leaderboard. Only the Christmas countdown is scheduled."),
    ]};
}
export function panelEmbed(round){
  if(!round)return {title:"🎄 Fancy a guessing game?",color:GREEN,description:"Type **!play** whenever you want a fresh Christmas word and five guesses. Type **!guess** to reopen your unfinished game."};
  const puzzle=pack.puzzles[round.puzzleId-1],used=round.guesses.length;
  return {title:"🎄 Jolly Guessathon · "+safe(round.ownerName,50)+" · Round "+round.number,color:GOLD,
    description:round.closed?"This game is complete. The word was **"+puzzle.answer.toUpperCase()+"**.\nType **!play** or use Play again for another word.":"A Christmas mystery is waiting. Click **Make a guess** or type **!guess your word**.\nThis is **"+safe(round.ownerName)+"'s** public game.",
    fields:[field("Guesses used",used+"/5",true),field("Guesses left",String(5-used),true),field("Best heat",round.bestHeat+"%",true),...(!round.closed?[field("Hint",round.hintUsed?round.hintText:"1 available · use !hint or Get a hint")]:[])],
    footer:{text:"!guess reopens this game · !play starts a new game"}};
}
export function receiptEmbed(r,settings){
  const filled=Math.round(r.heat/10),tile=r.heat>=80?"🟥":r.heat>=60?"🟧":r.heat>=40?"🟨":"🟦";
  const fields=[field("Best this round","**"+r.bestHeat+"%** · "+r.roundPoints.toLocaleString("en-US")+" round points",true),
    field("Added to your board","**+"+r.delta.toLocaleString("en-US")+"**\nBest record for this word: "+r.points.toLocaleString("en-US"),true)];
  if(r.previousHeat!==null){const delta=r.heat-r.previousHeat;fields.unshift(field("Thermometer trend",delta>0?"Warmer by "+delta+"% 🔥":delta<0?"Colder by "+(-delta)+"% ❄️":"Same heat as your last guess ↔️"));}
  if(r.solved||r.attempts===5)fields.push(field("Round finished","The word was **"+pack.puzzles[r.puzzleId-1].answer.toUpperCase()+"**.\nType **!play** or use Play again for another word."));
  else fields.push(field("Guesses left","**"+(5-r.attempts)+"/5** in this round. Use Make a guess or !guess your word."));
  const embed={title:r.solved?"🔥 HOT HOT HOT! You got it!":"🌡️ "+r.heat+"% · Guess "+r.attempts+"/5",color:r.solved?GREEN:r.heat>=80?RED:BLUE,
    description:"**Player:** "+safe(r.ownerName)+"\n**Guess:** "+safe(r.guess,64)+"\n"+tile.repeat(filled)+"⬛".repeat(10-filled)+" **"+r.heat+"%**\n\n"+r.feedback,fields,
    footer:{text:"Round "+r.number+" · Best result per word counts"}};
  if(r.solved&&settings.site)embed.image={url:settings.site+"/assets/guessathon_win.gif"};
  return embed;
}
export function receiptEmbeds(receipt,settings){
  const embeds=[receiptEmbed(receipt,settings)],media=settings.correctGuessMedia||(settings.site?settings.site+"/assets/Tsq5.gif":"");
  if(receipt.solved&&/^https:\/\//i.test(media))embeds.push({title:"🎉 Now THAT is jolly!",color:GREEN,image:{url:media}});
  return embeds;
}
export function progressEmbed(player){
  const sum=totals(player),fields=[];
  if(player.active){const r=player.active;fields.push(field("Current game · Round "+r.number,r.guesses.length?r.guesses.map((g,i)=>"**"+(i+1)+".** "+safe(g.guess,64)+" · **"+g.heat+"%** "+(g.solved?"🌟":"")).join("\n"):"No guesses yet. Type !guess to open your game."));
    fields.push(field("Round status",r.closed?"Finished. Type !play for a new game.":(5-r.guesses.length)+" guesses remaining"));}
  return {title:"🧦 "+safe(player.name||"Jolly member",50)+" · Game progress",color:GREEN,description:"**"+sum.points.toLocaleString("en-US")+"** board points · **"+sum.solves+"** words solved · **"+sum.rounds+"** rounds started",fields,
    footer:{text:"Previous Guessathon points retained · Chat/reactions earn zero game points"}};
}
export function shareCard(player){
  const r=player.active;if(!r)return "🎄 Jolly Guessathon\nType !play whenever you want a fresh game.";
  const square=(heat)=>heat===100?"🌟":heat>=80?"🟥":heat>=60?"🟧":heat>=40?"🟨":"🟦";
  return "🎄 Jolly Guessathon · "+safe(player.name)+" · Round "+r.number+"\n"+(r.guesses.map((g)=>square(g.heat)).join(" ")||"No guesses yet.")+"\n"+r.guesses.length+"/5 guesses · best "+r.bestHeat+"%\nPlay anytime with !play.";
}
export function lastGameEmbed(player){
  const r=[...player.history,player.active].filter((x)=>x?.closed).at(-1);
  return r?{title:"📁 "+safe(player.name,50)+" · Finished round "+r.number,color:GREEN,description:"The word was **"+pack.puzzles[r.puzzleId-1].answer.toUpperCase()+"**.\nBest heat: "+r.bestHeat+"% · "+r.guesses.length+"/5 guesses\nType !play for another round."}:
    {title:"📁 Your last completed game",color:BLUE,description:"No finished game yet. Type !play to start one."};
}
export function boardEmbed(rows){
  return {title:"🏆 THE JOLLY CHRISTMAS BOARD",color:GOLD,description:rows.length?rows.slice(0,20).map((r)=>"**"+r.rank+". "+safe(r.name,45)+"** · **"+r.points.toLocaleString("en-US")+"** pts · "+r.solves+" words solved").join("\n"):"No game points yet. Type !play whenever you want a game.",
    footer:{text:"Best result per word counts · Equal points and solves share rank"}};
}
export function boardCsv(rows){
  const cell=(value)=>{let text=String(value);if(/^[=+\-@\t\r\n]/.test(text))text="'"+text;return '"'+text.replaceAll('"','""')+'"';};
  return "\uFEFFrank,discord_user_id,display_name,points,words_solved,total_guesses,rounds_started\r\n"+rows.map((r)=>[r.rank,r.user,r.name,r.points,r.solves,r.attempts,r.rounds].map(cell).join(",")).join("\r\n");
}
