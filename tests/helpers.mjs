import { config } from "../lib/config.mjs";
import { Repository, Game } from "../lib/repository.mjs";

export class MemoryBlobs {
  constructor() {this.entries=new Map();this.version=0;}
  async getWithMetadata(key) {await Promise.resolve();const value=this.entries.get(key);return value?structuredClone(value):null;}
  async setJSON(key,value,conditions={}) {
    const old=this.entries.get(key);
    if (conditions.onlyIfNew&&old || conditions.onlyIfMatch&&conditions.onlyIfMatch!==old?.etag) return {modified:false};
    const etag=`"${++this.version}"`;this.entries.set(key,{data:structuredClone(value),etag,metadata:{}});return {modified:true,etag};
  }
  async *list({prefix=""}={}) {
    const entries=[...this.entries].filter(([key])=>key.startsWith(prefix)).map(([key,value])=>({key,etag:value.etag}));
    for (let i=0;i<entries.length;i+=2) yield {blobs:entries.slice(i,i+2)};
  }
}

export function fixture() {
  const settings=config({DISCORD_TOKEN:"test-only-token",DISCORD_APPLICATION_ID:"111111111111111111",GUILD_ID:"222222222222222222",URL:"https://jolly.example"});
  const blobs=new MemoryBlobs(),repo=new Repository(blobs,{backoff:false});
  let now=new Date("2026-12-10T18:00:00Z"),counter=0;
  const game=new Game(repo,{clock:()=>now,cooldown:0,pick:()=>0});
  const user="333333333333333333",guild=settings.guildId;
  function interaction(extra={}) {
    return {id:`request-${++counter}`,token:"test-interaction-token",application_id:settings.applicationId,
      guild_id:guild,channel_id:settings.gameChannel,type:2,
      member:{user:{id:user,username:"Player"},permissions:"0"},data:{name:"play"},...extra};
  }
  const submit=(text,extra={})=>game.submit({guild,user,name:"Player",text,requestId:`guess-${++counter}`,...extra});
  const start=(extra={})=>game.start({guild,user,name:"Player",requestId:`start-${++counter}`,...extra});
  return {settings,blobs,repo,game,user,guild,interaction,submit,start,setNow:(value)=>{now=new Date(value);},now:()=>now};
}

export class FakeDiscord {
  constructor(settings) {this.settings=settings;this.messages=new Map();this.sent=[];this.edits=[];this.replies=[];this.counter=700000000000000000n;}
  async channel(id) {return {id,guild_id:this.settings.guildId,type:0};}
  async editOriginal(interaction,data,files=[]) {this.replies.push({interaction,data:structuredClone(data),files});}
  async message(channel,id) {return this.messages.get(id)||null;}
  async recent() {return [...this.messages.values()].reverse();}
  async send(channel,data,files=[]) {
    const message={id:String(++this.counter),channel_id:channel,author:{id:this.settings.applicationId},...structuredClone(data)};
    this.messages.set(message.id,message);this.sent.push({channel,data:structuredClone(data),files});return message;
  }
  async edit(channel,id,data) {Object.assign(this.messages.get(id),structuredClone(data));this.edits.push({channel,id,data});return this.messages.get(id);}
}
