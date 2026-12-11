import { pack, GameError, localParts, revealed } from "./config.mjs";
import { evaluate } from "./heat.mjs";
import { guard, memberId, memberName } from "./security.mjs";
import { privateCallback, guessModal, panelEmbed, progressEmbed, rulesEmbed, receiptEmbeds, shareCard, boardEmbed, boardCsv, lastGameEmbed, buttons, safe } from "./views.mjs";
import { Publisher } from "./publisher.mjs";

export function options(interaction){const raw=interaction.data?.name==="jollyadmin"?interaction.data.options?.[0]?.options:interaction.data?.options;return Object.fromEntries((raw||[]).map((o)=>[o.name,o.value]));}
function findWord(components=[]){for(const c of components){if(c.custom_id==="word"&&typeof c.value==="string")return c.value;const nested=findWord(c.components||[c.component].filter(Boolean));if(nested!==undefined)return nested;}}
const random=(items)=>items[Math.floor(Math.random()*items.length)];
const guessId=(id)=>/^jolly:guess:r:([a-f0-9-]{36})$/i.exec(id||"")?.[1];
const hintId=(id)=>/^jolly:hints:r:([a-f0-9-]{36})$/i.exec(id||"")?.[1];

export function plan(interaction,settings){
  const host=interaction.data?.name==="jollyadmin",denied=guard(interaction,settings,{admin:host});
  if(denied)return {immediate:privateCallback({content:denied})};
  try{
    const o=options(interaction),name=interaction.data?.name,id=interaction.data?.custom_id;
    if(interaction.type===3&&guessId(id))return {immediate:guessModal(guessId(id))};
    if(interaction.type===5){
      if(guessId(id))return {job:"guess"};
      return {immediate:privateCallback({content:"That form belongs to the retired daily game. Use /play for a fresh game whenever you want. No guess was used."})};
    }
    if(interaction.type===2&&name==="jollyhelp"||interaction.type===3&&id==="jolly:rules:v2")return {immediate:privateCallback({embeds:[rulesEmbed()]})};
    if(interaction.type===2&&name==="jollyart")return {immediate:privateCallback({content:pack.fun.art[o.picture]||pack.fun.art.tree})};
    if(interaction.type===2&&name==="jolly"){
      if(o.mood==="image"){
        if(!settings.site)throw new Error("The Netlify site URL is not configured.");
        const number=Math.floor(Math.random()*35)+1,extension=number===33?"jpeg":"jpg";
        return {immediate:privateCallback({embeds:[{title:"Remember to be Jolly! 🎄",image:{url:`${settings.site}/assets/${number}.${extension}`}}]})};
      }
      return {immediate:privateCallback({content:random(o.mood==="secret"?pack.fun.secrets:pack.phrases)})};
    }
    if(host&&interaction.data.options?.[0]?.name==="preview"){
      const puzzle=pack.puzzles[o.day-1];if(!puzzle)throw new GameError("word","Choose a word number from 1 to 15.");
      let text=`**HOST SPOILER · Word ${o.day}: ${puzzle.answer}**\n${puzzle.hints.join("\n")}`;
      if(o.word!==undefined){const score=evaluate(o.day,o.word);text+=`\n\nSample: ${safe(o.word,64)} → **${score.heat}%** · ${score.method}\n${score.feedback}`;}
      return {immediate:privateCallback({content:text+"\n\nNo guesses or points were changed."})};
    }
    if(interaction.type===2){
      if(name==="guess")return {job:o.word===undefined?"resume":"guess"};
      if(name==="hint")return {job:"hint"};
      if(["lastgame","yesterday"].includes(name))return {job:"lastgame"};
      if(["play","jollyscore","leaderboard","share","jollyadmin"].includes(name))return {job:name};
    }
    if(interaction.type===3){
      if(["jolly:play:v3","jolly:guess:v2"].includes(id))return {job:"play"};
      if(hintId(id)||id==="jolly:hints:v2")return {job:"hint"};
      if(id==="jolly:progress:v2")return {job:"jollyscore"};
      if(id==="jolly:share:v2")return {job:"share"};
    }
    return {immediate:privateCallback({content:"Use /play to start a fresh guessing game, or say help for the original Jolly Bot commands."})};
  }catch(error){if(error instanceof GameError)return {immediate:privateCallback({content:error.message})};throw error;}
}

export async function processInteraction(interaction,settings,game,discord){
  const planning=plan(interaction,settings);
  if(!planning.job){if(planning.immediate?.type===4)await discord.editOriginal(interaction,planning.immediate.data);return;}
  const guild=interaction.guild_id,user=memberId(interaction),o=options(interaction);
  let data,files=[];
  try{
    switch(planning.job){
      case "play":{
        const round=await game.start({guild,user,name:memberName(interaction),requestId:interaction.id});
        data={embeds:[panelEmbed(round)],components:buttons(round)};break;
      }
      case "resume":{
        const player=await game.repo.player(guild,user);
        if(!player.active)throw new GameError("no_round","Use /play to start a fresh game first.");
        data={embeds:[panelEmbed(player.active)],components:buttons(player.active)};break;
      }
      case "guess":{
        const receipt=await game.submit({guild,user,name:memberName(interaction),text:interaction.type===5?findWord(interaction.data.components):o.word,
          requestId:interaction.id,expectedRound:interaction.type===5?guessId(interaction.data.custom_id):undefined});
        const player=await game.repo.player(guild,user);
        data={embeds:receiptEmbeds(receipt,settings),components:buttons(player.active)};break;
      }
      case "hint":{
        const round=await game.hint({guild,user,requestId:interaction.id,expectedRound:hintId(interaction.data?.custom_id)});
        data={embeds:[panelEmbed(round)],components:buttons(round)};break;
      }
      case "jollyscore":{
        const player=await game.repo.player(guild,user);data={embeds:[progressEmbed(player)],components:buttons(player.active)};break;
      }
      case "lastgame":data={embeds:[lastGameEmbed(await game.repo.player(guild,user))]};break;
      case "share":data={content:shareCard(await game.repo.player(guild,user))+"\n\nCopy this card into chat if you like. It contains no guessed words."};break;
      case "leaderboard":{
        const rows=await game.board(guild);data={embeds:[boardEmbed(rows)]};if(o.file)files=[{name:"jolly_christmas_board.csv",content:boardCsv(rows),type:"text/csv"}];break;
      }
      case "jollyadmin":{
        const action=interaction.data.options?.[0]?.name,publisher=new Publisher(settings,game,discord);
        if(action==="pause"||action==="resume"){
          await game.repo.setPaused(guild,action==="pause",interaction.id);data={content:action==="pause"?"Word games paused. Saved points and the Christmas countdown are intact.":"Word games resumed. /play starts a fresh round whenever members want."};
        }else if(action==="panel")data={content:await publisher.publishInvite()};
        else if(action==="countdown")data={content:await publisher.publishCountdown()};
        else if(action==="export"){const rows=await game.board(guild);data={embeds:[boardEmbed(rows)]};files=[{name:"jolly_christmas_board.csv",content:boardCsv(rows),type:"text/csv"}];}
        else if(action==="status"){
          await publisher.validateChannels();const meta=await game.repo.meta(guild),local=localParts(game.clock());
          data={content:`🛠️ **Jolly Bot status**\nGame: **on demand, five guesses per round**\nUse /play anytime; /guess reopens the current round.\nPaused: **${meta.paused}** · board unlocked: **${revealed(game.clock())}**\nScheduled posts: **Christmas countdown only**\nCentral date: \`${local.date}\`\nCountdown channel: <#${settings.announcementChannel}>\nStorage: Netlify Blobs; previous game points retained.\nOriginal chat replies and reactions require the Python chat worker to be running.`};
        }else data={content:"Use /jollyadmin status for setup, panel for an optional game invitation, or countdown for the Christmas countdown."};
        break;
      }
    }
  }catch(error){if(!(error instanceof GameError))throw error;data={content:error.message};}
  await discord.editOriginal(interaction,data,files);
}
