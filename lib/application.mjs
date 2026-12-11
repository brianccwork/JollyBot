import { pack, GameError, activeDay, currentDay, localParts, revealed } from "./config.mjs";
import { evaluate } from "./heat.mjs";
import { guard, memberId, memberName } from "./security.mjs";
import { privateCallback, guessModal, panelEmbed, progressEmbed, rulesEmbed, receiptEmbed, shareCard, boardEmbed, boardCsv, yesterdayEmbed, buttons, safe } from "./views.mjs";
import { Publisher } from "./publisher.mjs";

export function options(interaction) {
  const raw=interaction.data?.name==="jollyadmin"?interaction.data.options?.[0]?.options:interaction.data?.options;
  return Object.fromEntries((raw||[]).map((o)=>[o.name,o.value]));
}
function findWord(components=[]) {
  for (const c of components) {
    if (c.custom_id==="word"&&typeof c.value==="string") return c.value;
    const nested=findWord(c.components||[c.component].filter(Boolean));
    if (nested!==undefined) return nested;
  }
}
function random(items) { return items[Math.floor(Math.random()*items.length)]; }

// The HTTP receiver performs only local work before acknowledging Discord.
export function plan(interaction,settings,now=new Date()) {
  const isAdmin=interaction.data?.name==="jollyadmin";
  const denied=guard(interaction,settings,{admin:isAdmin});
  if (denied) return {immediate:privateCallback({content:denied})};
  try {
    const o=options(interaction),name=interaction.data?.name,id=interaction.data?.custom_id;
    if (interaction.type===2&&name==="guess"&&o.word===undefined || interaction.type===3&&id==="jolly:guess:v2") return {immediate:guessModal(activeDay(now))};
    if (interaction.type===2&&name==="jollyhelp" || interaction.type===3&&id==="jolly:rules:v2") return {immediate:privateCallback({embeds:[rulesEmbed()]})};
    if (interaction.type===2&&name==="hint" || interaction.type===3&&id==="jolly:hints:v2") {activeDay(now);return {immediate:privateCallback({embeds:[panelEmbed(now)]})};}
    if (interaction.type===2&&name==="yesterday") return {immediate:privateCallback({embeds:[yesterdayEmbed(now)]})};
    if (interaction.type===2&&name==="jollyart") return {immediate:privateCallback({content:pack.fun.art[o.picture]||pack.fun.art.tree})};
    if (interaction.type===2&&name==="jolly") {
      if (o.mood==="image") {
        if (!settings.site) throw new Error("The Netlify site URL is not configured.");
        const number=Math.floor(Math.random()*35)+1,extension=number===33?"jpeg":"jpg";
        return {immediate:privateCallback({embeds:[{title:"Remember to be Jolly! 🎄",image:{url:`${settings.site}/assets/${number}.${extension}`}}]})};
      }
      return {immediate:privateCallback({content:random(o.mood==="secret"?pack.fun.secrets:pack.phrases)})};
    }
    if (isAdmin&&interaction.data.options?.[0]?.name==="preview") {
      const day=o.day,p=pack.puzzles[day-1];
      if (!p) throw new GameError("day","Choose a puzzle day from 1 to 15.");
      let text=`**HOST SPOILER · Day ${day}: ${p.answer}**\n${p.hints.join("\n")}`;
      if (o.word!==undefined) {
        const score=evaluate(day,o.word);
        text+=`\n\nSample: ${safe(o.word,64)} → **${score.heat}%** · ${score.method}\n${score.feedback}`;
      }
      return {immediate:privateCallback({content:text+"\n\nPreview changes no points or guesses. Keep answers off public channels."})};
    }
    if (interaction.type===2&&name==="guess") {activeDay(now);return {job:"guess"};}
    if (interaction.type===5&&/^jolly:guess:[^:]+:\d+$/.test(id||"")) return {job:"guess"};
    if (interaction.type===2&&["play","jollyscore","leaderboard","share","jollyadmin"].includes(name)) return {job:name};
    if (interaction.type===3&&["jolly:progress:v2","jolly:share:v2"].includes(id)) return {job:id.includes(":progress:")?"jollyscore":"share"};
    return {immediate:privateCallback({content:"That control is from an older Jolly Bot version. Use `/play` for fresh controls."})};
  } catch (error) {
    if (error instanceof GameError) return {immediate:privateCallback({content:error.message})};
    throw error;
  }
}

export async function processInteraction(interaction,settings,game,discord,{signedAt=new Date()}={}) {
  const planning=plan(interaction,settings,game.clock());
  if (!planning.job) {
    if (planning.immediate?.type===4) await discord.editOriginal(interaction,planning.immediate.data);
    return;
  }
  const guild=interaction.guild_id,user=memberId(interaction),o=options(interaction);
  let data,files=[];
  try {
    switch (planning.job) {
      case "guess": {
        let expectedDay=currentDay(signedAt),expectedSeason=pack.event.event_id,text=o.word;
        if (interaction.type===5) {
          const pieces=interaction.data.custom_id.split(":");
          expectedDay=Number(pieces[3]);expectedSeason=pieces[2];text=findWord(interaction.data.components);
        }
        const receipt=await game.submit({guild,user,name:memberName(interaction),text,requestId:interaction.id,expectedDay,expectedSeason});
        data={embeds:[receiptEmbed(receipt,settings)],components:buttons()};break;
      }
      case "play": {
        const meta=await game.repo.meta(guild);
        data={embeds:[panelEmbed(game.clock(),meta.paused)],components:buttons()};break;
      }
      case "jollyscore":data={embeds:[progressEmbed(await game.repo.player(guild,user),game.clock())]};break;
      case "share":data={content:shareCard(await game.repo.player(guild,user),game.clock())+"\n\nCopy this card into chat if you want. It contains no guesses or answers."};break;
      case "leaderboard": {
        const rows=await game.board(guild);data={embeds:[boardEmbed(rows)]};
        if (o.file) files=[{name:"jolly_christmas_board.csv",content:boardCsv(rows),type:"text/csv"}];break;
      }
      case "jollyadmin": {
        const action=interaction.data.options?.[0]?.name;
        if (action==="pause"||action==="resume") {
          await game.repo.setPaused(guild,action==="pause",interaction.id);
          data={content:action==="pause"?"Guessathon paused. Saved points are intact. Daily deadlines and hint times keep running.":"Guessathon resumed. Saved guesses and points are intact."};
        } else if (action==="panel") data={content:await new Publisher(settings,game,discord).publish({manual:true})};
        else if (action==="export") {const rows=await game.board(guild);data={embeds:[boardEmbed(rows)]};files=[{name:"jolly_christmas_board.csv",content:boardCsv(rows),type:"text/csv"}];}
        else if (action==="status") {
          await new Publisher(settings,game,discord).validateChannels();
          const meta=await game.repo.meta(guild),local=localParts(game.clock());
          data={content:`🛠️ **Netlify Guessathon host status**\nSeason: \`${pack.event.event_id}\`\nCentral time: \`${local.date} ${String(local.hour).padStart(2,"0")}:${String(local.minute).padStart(2,"0")}\`\nDay: **${currentDay(game.clock())||"closed"}/15** · paused: **${meta.paused}**\nBoard revealed: **${revealed(game.clock())}**\nGame channel: <#${settings.gameChannel}>\nFinal channel: <#${settings.announcementChannel}>\nRestrict commands to game channel: **${settings.restrict}**\nStorage: **Netlify Blobs, strong reads and conditional writes**\nChannel access and saved state verified. Scheduled posts run every five minutes.`};
        } else data={content:"Use `/jollyadmin status` to check setup or `/jollyadmin panel` to publish the game."};
        break;
      }
    }
  } catch (error) {
    if (!(error instanceof GameError)) throw error;
    data={content:error.message};
  }
  await discord.editOriginal(interaction,data,files);
}
