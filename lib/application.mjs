import { pack, GameError, localParts, revealed } from "./config.mjs";
import { evaluate } from "./heat.mjs";
import { guard, memberId, memberName } from "./security.mjs";
import { privateCallback, publicCallback, guessModal, rulesEmbed, boardEmbed, boardCsv, safe } from "./views.mjs";
import { playAction } from "./play.mjs";
import { Publisher } from "./publisher.mjs";

export function options(interaction){
  return Object.fromEntries((interaction.data?.options?.[0]?.options||[]).map((o)=>[o.name,o.value]));
}
function findWord(components=[]){
  for(const c of components){
    if(c.custom_id==="word"&&typeof c.value==="string")return c.value;
    const nested=findWord(c.components||[c.component].filter(Boolean));if(nested!==undefined)return nested;
  }
}
export function ownedControl(id){
  const match=/^jolly:(guess|again|progress|share|hint):r:(\d{17,20}):([a-f0-9-]{36})$/i.exec(id||"");
  return match?{action:match[1],owner:match[2],round:match[3]}:null;
}
export function plan(interaction,settings){
  const host=interaction.type===2&&interaction.data?.name==="jollyadmin";
  const denied=guard(interaction,settings,{admin:host});
  if(denied)return {immediate:privateCallback({content:denied})};
  const id=interaction.data?.custom_id,o=options(interaction),control=ownedControl(id);
  if(control&&control.owner!==memberId(interaction))return {immediate:privateCallback({content:"This is another member's game. Type !play for your own word, or !guess to reopen your game. No guesses were used."})};
  if(interaction.type===3&&control){
    if(control.action==="guess")return {immediate:guessModal(control.owner,control.round)};
    return {job:{again:"play",progress:"jollyscore",share:"share",hint:"hint"}[control.action],public:true};
  }
  if(interaction.type===5&&control?.action==="guess")return {job:"guess",public:true};
  if(interaction.type===3&&id==="jolly:rules:v3")return {immediate:publicCallback({embeds:[rulesEmbed()]})};
  if(host){
    if(interaction.data.options?.[0]?.name==="preview"){
      const puzzle=pack.puzzles[o.day-1];
      if(!puzzle)return {immediate:privateCallback({content:"Choose a word profile from 1 to 100."})};
      let text="**HOST SPOILER · Word "+o.day+": "+puzzle.answer+"**";
      if(o.word!==undefined){const score=evaluate(o.day,o.word);text+="\n\nSample: "+safe(o.word,64)+" → **"+score.heat+"%** · "+score.method+"\n"+score.feedback;}
      return {immediate:privateCallback({content:text+"\n\nNo guesses or points were changed."})};
    }
    return {job:"jollyadmin",public:false};
  }
  return {immediate:privateCallback({content:"Type !play to start a public word game. Type !guess to reopen your current round, or !guess your word to submit. Say help for all Jolly Bot commands. No guess was used."})};
}
export async function processInteraction(interaction,settings,game,discord){
  const planning=plan(interaction,settings);
  if(!planning.job){
    if(planning.immediate?.type===4)await discord.editOriginal(interaction,planning.immediate.data);
    return;
  }
  const guild=interaction.guild_id,user=memberId(interaction),control=ownedControl(interaction.data?.custom_id);
  let data,files=[];
  try{
    if(planning.job!=="jollyadmin"){
      data=await playAction({action:planning.job,guild,user,name:memberName(interaction),requestId:interaction.id,
        text:findWord(interaction.data.components),expectedRound:control?.round},game,settings);
    }else{
      const action=interaction.data.options?.[0]?.name,publisher=new Publisher(settings,game,discord);
      if(action==="pause"||action==="resume"){
        await game.repo.setPaused(guild,action==="pause",interaction.id);
        data={content:action==="pause"?"Word games paused. Saved points and the Christmas countdown are intact.":"Word games resumed. Type !play for a fresh round, or !guess to continue."};
      }else if(action==="panel")data={content:await publisher.publishInvite()};
      else if(action==="countdown")data={content:await publisher.publishCountdown()};
      else if(action==="export"){
        const rows=await game.board(guild);data={embeds:[boardEmbed(rows)]};
        files=[{name:"jolly_christmas_board.csv",content:boardCsv(rows),type:"text/csv"}];
      }else if(action==="status"){
        await publisher.validateChannels();const meta=await game.repo.meta(guild),local=localParts(game.clock());
        data={content:"🛠️ **Jolly Bot status**\nGame: **public, on demand · 100 Christmas words · five guesses per round**\n!play starts a game; !guess reopens it.\nPaused: **"+meta.paused+"** · board unlocked: **"+revealed(game.clock())+"**\nScheduled posts: **Christmas countdown only**\nCentral date: "+local.date+"\nCountdown channel: <#"+settings.announcementChannel+">\nStorage: Netlify Blobs; previous game points retained.\nKeep the Python worker running for prefix commands, chat and reactions."};
      }else data={content:"Use the host status control to check setup, or countdown to post today's countdown."};
    }
  }catch(error){if(!(error instanceof GameError))throw error;data={content:error.message,components:[]};}
  // Visibility was selected in the initial acknowledgement. Public games stay public.
  await discord.editOriginal(interaction,data,files);
}
