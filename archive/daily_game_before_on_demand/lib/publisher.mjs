import { createHash } from "node:crypto";
import { pack, currentDay, revealed } from "./config.mjs";
import { panelEmbed, yesterdayEmbed, boardEmbed, boardCsv, buttons, rulesEmbed } from "./views.mjs";

export class Publisher {
  constructor(settings,game,discord) { this.settings=settings;this.game=game;this.repo=game.repo;this.discord=discord; }
  async validateChannels() {
    for (const id of new Set([this.settings.gameChannel,this.settings.announcementChannel])) {
      const channel=await this.discord.channel(id);
      if (channel.guild_id!==this.settings.guildId || ![0,5,10,11,12].includes(channel.type)) throw new Error("Both configured channel IDs must be accessible text channels or threads inside GUILD_ID.");
    }
  }
  async publish({manual=false}={}) {
    const now=this.game.clock(),day=currentDay(now),final=revealed(now),s=this.settings;
    if (!day&&!final&&!manual) return "The season has not opened yet.";
    const kind=final?"final":day?`daily-${day}`:"welcome",channel=final?s.announcementChannel:s.gameChannel;
    const previous=await this.repo.postState(s.guildId,kind);
    if (final&&previous?.message&&previous.channel===channel&&!manual) return "The final board is already posted.";
    const claim=await this.repo.claimPost(s.guildId,kind,now);
    if (!claim) return "Another publisher is refreshing the panel. Try again shortly.";
    try {
      await this.validateChannels();
      const meta=await this.repo.meta(s.guildId);
      let embeds,files=[];
      if (final) {
        const board=await this.game.board(s.guildId);
        embeds=[boardEmbed(board)];
        files=[{name:"jolly_christmas_board.csv",content:boardCsv(board),type:"text/csv"}];
      } else {
        embeds=[panelEmbed(now,meta.paused)];
        if (day>1) embeds.push(yesterdayEmbed(now));
        if (!day) embeds.push(rulesEmbed());
      }
      const marker=`Guessathon · ${pack.event.event_id} · ${kind}`;
      embeds[0].footer={text:`${embeds[0].footer?.text||""}\n${marker}`.trim()};
      const data={embeds,components:final?[]:buttons()};
      const hash=createHash("sha256").update(JSON.stringify(data)).digest("hex");
      let message=null;
      if (claim.channel===channel&&claim.message) {
        if (claim.contentHash===hash&&!manual) {await this.repo.finishPost(claim);return "The official panel is up to date.";}
        message=await this.discord.message(channel,claim.message);
      }
      if (!message) {
        const recent=await this.discord.recent(channel);
        message=recent.find((m)=>m.author?.id===s.applicationId&&m.embeds?.[0]?.footer?.text?.split("\n").at(-1)===marker)||null;
      }
      if (!message) message=await this.discord.send(channel,data,files);
      else if (manual||claim.contentHash!==hash) await this.discord.edit(channel,message.id,data);
      await this.repo.finishPost(claim,{channel,message:message.id,contentHash:hash});
      return final?"The Christmas board is published.":`The official panel is ready in <#${channel}>.`;
    } catch (error) {
      // An uncertain Discord send is reconciled by its marker on the next run.
      await this.repo.finishPost(claim).catch(()=>{});
      throw error;
    }
  }
}
