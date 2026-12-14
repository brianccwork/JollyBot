import { config, GameError, requireId } from "./config.mjs";
import { verifyChat } from "./security.mjs";
import { playAction } from "./play.mjs";
import { messageNonce } from "./publisher.mjs";

const actions=new Set(["play","resume","guess","hint","jollyscore","lastgame","share","leaderboard"]);
const json=(data,status=200)=>Response.json(data,{status,headers:{"cache-control":"no-store"}});
export function validatePrefix(payload){
  if(!payload||!actions.has(payload.action))throw new Error("Invalid action.");
  for(const key of ["guildId","channelId","userId","messageId"])requireId(payload[key],key);
  if(typeof payload.userName!=="string"||!payload.userName.trim()||payload.userName.length>160)throw new Error("Invalid display name.");
  if(payload.action==="guess"&&typeof payload.word!=="string")throw new Error("A guess is required.");
  return payload;
}
export class PrefixGame{
  constructor(settings,game,discord){this.settings=settings;this.game=game;this.repo=game.repo;this.discord=discord;}
  async run(payload){
    const p=validatePrefix(payload),s=this.settings;
    if(p.guildId!==s.guildId)throw new GameError("guild","Use Jolly Bot inside its configured server.");
    const channel=await this.discord.channel(p.channelId);
    if(channel.guild_id!==s.guildId||![0,5,10,11,12].includes(channel.type))throw new GameError("channel","Use Jolly Bot in a text channel inside its configured server.");
    const key="chat-"+p.messageId,old=await this.repo.postState(p.guildId,key);
    if(old?.message)return {ok:true,messageId:old.message,replayed:true};
    const claim=await this.repo.claimPost(p.guildId,key,this.game.clock());
    if(!claim)return {ok:false,retry:true};
    try{
      if(claim.message){await this.repo.finishPost(claim);return {ok:true,messageId:claim.message,replayed:true};}
      const nonce=messageNonce(p.guildId,key);
      // Replies let a retry recover a send whose acknowledgement was lost.
      const recent=await this.discord.recent(p.channelId);
      let message=recent.find((m)=>m.author?.id===s.applicationId&&(m.message_reference?.message_id===p.messageId||m.nonce===nonce));
      if(!message){
        let data;
        try{
          if(s.restrict&&p.channelId!==s.gameChannel)throw new GameError("channel","Play the Guessathon in <#"+s.gameChannel+">.");
          data=await playAction({action:p.action,guild:p.guildId,user:p.userId,name:p.userName,requestId:"chat:"+p.messageId,text:p.word},this.game,s);
        }catch(error){if(!(error instanceof GameError))throw error;data={content:error.message};}
        message=await this.discord.send(p.channelId,{...data,nonce,enforce_nonce:true,
          message_reference:{message_id:p.messageId,channel_id:p.channelId,fail_if_not_exists:false}});
      }
      await this.repo.finishPost(claim,{channel:p.channelId,message:message.id});
      return {ok:true,messageId:message.id};
    }catch(error){await this.repo.finishPost(claim).catch(()=>{});throw error;}
  }
}
export function prefixReceiver({settingsFactory=config,services,clock=()=>new Date()}={}){
  return async(request)=>{
    if(request.method!=="POST")return new Response("Signed chat commands only.",{status:405,headers:{allow:"POST"}});
    const raw=await request.text();if(raw.length>10000)return new Response("Payload too large.",{status:413});
    let settings;
    try{settings=settingsFactory();}catch{return json({ok:false,error:"Service configuration needs attention."},503);}
    if(!verifyChat(raw,request.headers,settings.token,clock().getTime()))return new Response("Invalid signature.",{status:401});
    let payload;try{payload=validatePrefix(JSON.parse(raw));}catch{return json({ok:false,error:"Invalid command payload."},400);}
    if(payload.guildId!==settings.guildId)return json({ok:false,error:"Wrong server."},403);
    try{
      const {game,discord}=services(settings);
      const result=await new PrefixGame(settings,game,discord).run(payload);
      return json(result,result.retry?503:200);
    }catch(error){
      console.error("Chat game request failed:",error.name,error.status||"");
      return json({ok:false,error:"The game service could not finish. Type !guess to reopen your round."},error instanceof GameError?400:503);
    }
  };
}
