import { randomUUID } from "node:crypto";
import { GameError, pack, fingerprint, activeDay, revealed } from "./config.mjs";
import { evaluate } from "./heat.mjs";

const pause = (ms) => new Promise((resolve)=>setTimeout(resolve,ms));

export class Repository {
  constructor(store, {backoff=true}={}) { this.store=store; this.backoff=backoff; }
  prefix(guild) { return `${pack.event.event_id}/${guild}/`; }
  playerKey(guild,user) { return `${this.prefix(guild)}players/${user}`; }
  async read(key) { return this.store.getWithMetadata(key,{type:"json",consistency:"strong"}); }
  async mutate(key, change) {
    for (let attempt=0;attempt<24;attempt++) {
      const old=await this.read(key);
      if (old&&typeof old.etag!=="string") throw new Error("Storage returned no ETag; refusing an unsafe update.");
      const outcome=change(old?structuredClone(old.data):null);
      if (outcome.unchanged) return outcome.result;
      const written=await this.store.setJSON(key,outcome.value,old?{onlyIfMatch:old.etag}:{onlyIfNew:true});
      if (written.modified) return outcome.result;
      if (this.backoff) await pause(Math.min(100,5*(attempt+1)));
    }
    throw new GameError("busy","The workshop is busy. Check My progress, then try again in a moment.");
  }
  async meta(guild) {
    return this.mutate(`${this.prefix(guild)}settings`,(old)=>{
      if (old && old.fingerprint!==fingerprint) throw new GameError("rules_changed","The season files changed after this season was initialized. The host must restore the original pack or use a new event ID.");
      const value=old||{fingerprint,paused:false};
      return {value,result:value,unchanged:!!old};
    });
  }
  async setPaused(guild,paused,requestId) {
    await this.meta(guild);
    return this.mutate(`${this.prefix(guild)}settings`,(value)=>{
      value.controls ||= [];
      if (requestId&&value.controls.includes(requestId)) return {unchanged:true,result:value.paused};
      value.paused=paused;
      if (requestId) value.controls=[...value.controls.slice(-199),requestId];
      return {value,result:paused};
    });
  }
  async player(guild,user) { return (await this.read(this.playerKey(guild,user)))?.data || {user,name:"",days:{}}; }
  async players(guild) {
    const keys=[];
    for await (const page of this.store.list({prefix:`${this.prefix(guild)}players/`,paginate:true})) for (const row of page.blobs) keys.push(row.key);
    const values=[];
    for (let i=0;i<keys.length;i+=16) {
      const batch=await Promise.all(keys.slice(i,i+16).map((key)=>this.read(key)));
      for (const item of batch) if (item?.data) values.push(item.data);
    }
    return values;
  }
  async claimPost(guild,key,now) {
    const owner=randomUUID();
    const storageKey=`${this.prefix(guild)}posts/${key}`;
    const state=await this.mutate(storageKey,(old)=>{
      if (old?.leaseUntil>now.getTime()) return {unchanged:true,result:null};
      const value={...(old||{}),owner,leaseUntil:now.getTime()+120000};
      return {value,result:value};
    });
    return state?{...state,key:storageKey}:null;
  }
  async finishPost(claim,fields={}) {
    return this.mutate(claim.key,(old)=>{
      if (!old || old.owner!==claim.owner) throw new GameError("lease","Another publisher took over. The next scheduled run will reconcile the message.");
      const value={...old,...fields,leaseUntil:0};
      return {value,result:value};
    });
  }
  async postState(guild,key) { return (await this.read(`${this.prefix(guild)}posts/${key}`))?.data; }
}

export function totals(player) {
  return Object.values(player.days).reduce((sum,day)=>({
    points:sum.points+day.points,solves:sum.solves+Number(day.solved),
    attempts:sum.attempts+day.guesses.length,days:sum.days+1,
  }),{points:0,solves:0,attempts:0,days:0});
}

export class Game {
  constructor(repo,{clock=()=>new Date(),cooldown=2}={}) { this.repo=repo; this.clock=clock; this.cooldown=cooldown; }
  async submit({guild,user,name,text,requestId,expectedDay,expectedSeason}) {
    const now=this.clock(),day=activeDay(now);
    if (expectedDay!==undefined && day!==expectedDay || expectedSeason && expectedSeason!==pack.event.event_id) throw new GameError("expired","A new word has opened since that form was created. Open a fresh form; no guess was used.");
    const score=evaluate(day,text);
    if ((await this.repo.meta(guild)).paused) throw new GameError("paused","The host has paused the Guessathon. No guess was used.");
    return this.repo.mutate(this.repo.playerKey(guild,user),(old)=>{
      const player=old||{user,name,days:{},fingerprint};
      if (player.fingerprint!==fingerprint) throw new GameError("rules_changed","This player's season rules do not match the deployed puzzle pack.");
      for (const previous of Object.values(player.days)) {
        const replay=previous.guesses.find((g)=>g.requestId===requestId);
        if (replay) return {unchanged:true,result:{...replay,replayed:true}};
      }
      const record=player.days[day]||{guesses:[],bestHeat:0,points:0,solved:false};
      if (record.guesses.some((g)=>g.normalized===score.normalized)) throw new GameError("duplicate","You already tried that word today. No guess was used.");
      if (record.solved) throw new GameError("solved","You already solved today's word! Come back tomorrow. No guess was used.");
      if (record.guesses.length>=5) throw new GameError("limit","All five guesses have been used today. Tomorrow brings a new word and five fresh guesses.");
      const last=record.guesses.at(-1);
      if (last && now.getTime()-Date.parse(last.created)<this.cooldown*1000) throw new GameError("cooldown","Give the thermometer a moment, then try again. No guess was used.");
      const bestHeat=Math.max(record.bestHeat,score.heat);
      const points=bestHeat*pack.event.points_per_heat+(score.solved?pack.event.solve_bonus:0);
      const receipt={...score,requestId,day,guess:text.trim(),attempts:record.guesses.length+1,
        bestHeat,points,delta:points-record.points,previousHeat:last?.heat??null,created:now.toISOString()};
      record.guesses.push(receipt);
      Object.assign(record,{bestHeat,points,solved:score.solved});
      player.days[day]=record; player.name=String(name).slice(0,80);
      return {value:player,result:receipt};
    });
  }
  async board(guild) {
    if (!revealed(this.clock())) throw new GameError("sealed","The Jolly Christmas Board is sealed until December 25. Use My progress for your own points.");
    await this.repo.meta(guild);
    const rows=(await this.repo.players(guild)).map((p)=>({user:p.user,name:p.name,...totals(p)}));
    rows.sort((a,b)=>b.points-a.points||b.solves-a.solves||a.attempts-b.attempts||a.user.localeCompare(b.user));
    let previous="",rank=0;
    return rows.map((row,i)=>{
      const key=`${row.points}/${row.solves}/${row.attempts}`;
      if (key!==previous) rank=i+1;
      previous=key;
      return {...row,rank};
    });
  }
}
