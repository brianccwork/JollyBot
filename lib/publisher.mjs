import { createHash } from "node:crypto";
import { localParts, pack } from "./config.mjs";
import { panelEmbed } from "./views.mjs";

export const messageNonce=(guild,key)=>createHash("sha256").update(guild+"/"+key).digest("hex").slice(0,24);
export class Publisher{
  constructor(settings,game,discord){this.settings=settings;this.game=game;this.repo=game.repo;this.discord=discord;}
  async validateChannels(){
    for(const id of new Set([this.settings.gameChannel,this.settings.announcementChannel])){
      const channel=await this.discord.channel(id);
      if(channel.guild_id!==this.settings.guildId||![0,5,10,11,12].includes(channel.type))throw new Error("Configured channels must be accessible text channels or threads inside GUILD_ID.");
    }
  }
  async publishMessage(key,channel,data,{force=false}={}){
    const s=this.settings,claim=await this.repo.claimPost(s.guildId,key,this.game.clock());
    if(!claim)return "Another countdown/panel update is already running.";
    try{
      await this.validateChannels();
      const contentHash=createHash("sha256").update(JSON.stringify(data)).digest("hex");
      let message=claim.channel===channel&&claim.message?await this.discord.message(channel,claim.message):null;
      if(!force&&message&&claim.contentHash===contentHash){
        await this.repo.finishPost(claim);return "Today's countdown/panel is already posted.";
      }
      const nonce=messageNonce(s.guildId,key);
      if(!message){
        const recent=await this.discord.recent(channel),date=key.startsWith("countdown-")?key.slice(10):null;
        message=recent.find((m)=>{
          if(m.author?.id!==s.applicationId)return false;
          if(m.nonce===nonce)return true;
          // Upgrade an older countdown and remove its visible tracking footer.
          if(m.embeds?.[0]?.footer?.text?.includes("Jolly Bot · "+pack.event.event_id+" · "+key))return true;
          const same=m.embeds?.[0]?.title===data.embeds[0].title&&m.embeds?.[0]?.description===data.embeds[0].description;
          return same&&(!date||m.timestamp&&localParts(new Date(m.timestamp)).date===date);
        })||null;
      }
      if(message)await this.discord.edit(channel,message.id,data);
      else message=await this.discord.send(channel,{...data,nonce,enforce_nonce:true});
      await this.repo.finishPost(claim,{channel,message:message.id,contentHash});
      return "Posted in <#"+channel+">.";
    }catch(error){await this.repo.finishPost(claim).catch(()=>{});throw error;}
  }
  async publishCountdown(){
    const date=localParts(this.game.clock()).date,year=pack.event.reveal_date.slice(0,4);
    if(date<year+"-12-01"||date>year+"-12-25")return "Outside the Christmas countdown dates.";
    const days=Math.round((Date.parse(year+"-12-25")-Date.parse(date))/86400000);
    const embed={title:days===0?"🎄 MERRY CHRISTMAS! 🎅":"🎄 "+days+" day"+(days===1?"":"s")+" until Christmas!",color:0x218c62,
      description:days===0?"Have the jolliest Christmas of them all!":"Christmas is getting closer. Stay jolly! 🎅"};
    return this.publishMessage("countdown-"+date,this.settings.announcementChannel,{embeds:[embed],components:[]});
  }
  async publishInvite(){
    return this.publishMessage("game-invitation",this.settings.gameChannel,{embeds:[panelEmbed(null)],components:[]},{force:true});
  }
}
