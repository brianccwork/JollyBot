import { randomUUID, randomInt } from "node:crypto";
import { GameError, pack, fingerprint, revealed } from "./config.mjs";
import { evaluate, validateGuess } from "./heat.mjs";

const sleep=(ms)=>new Promise((resolve)=>setTimeout(resolve,ms));
export const PLAY_ID=`jolly-play-${pack.event.event_id}`;
function emptyPlayer(user) {return {schema:2,fingerprint,user,name:"",ledger:{},active:null,history:[],seen:[],events:[],roundsStarted:0,newAttempts:0,legacyAttempts:0};}
function mergeLegacy(player,legacy) {
  const value=structuredClone(player);
  if (!legacy?.days) return value;
  value.legacyAttempts=0;
  for(const [puzzleId,day] of Object.entries(legacy.days)) {
    value.legacyAttempts+=(day.guesses||[]).length;
    const old=value.ledger[puzzleId];
    if(!old||day.points>old.points) value.ledger[puzzleId]={points:day.points,heat:day.bestHeat,solved:!!day.solved};
  }
  if(!value.name) value.name=legacy.name||"Jolly member";
  return value;
}
export function totals(player) {
  const values=Object.values(player.ledger||{});
  return {points:values.reduce((n,x)=>n+x.points,0),solves:values.filter((x)=>x.solved).length,
    attempts:(player.newAttempts||0)+(player.legacyAttempts||0),words:values.length,rounds:player.roundsStarted||0};
}
function remember(player,id,type,result) {
  player.events=[...(player.events||[]).slice(-255),{id,type,result:structuredClone(result)}];
}
function replay(player,id,type) {
  const entry=player.events?.find((e)=>e.id===id);
  if(entry&&entry.type!==type) throw new GameError("interaction","This interaction belongs to another action.");
  return entry?.result;
}
function hydrate(old,seed){
  const player=structuredClone(old||seed);
  for(const [id,score] of Object.entries(seed.ledger))if(!player.ledger[id]||score.points>player.ledger[id].points)player.ledger[id]=score;
  player.legacyAttempts=seed.legacyAttempts;
  return player;
}

export class Repository {
  constructor(store,{backoff=true}={}) {this.store=store;this.backoff=backoff;}
  prefix(guild) {return `${PLAY_ID}/${guild}/`;}
  legacyPrefix(guild) {return `${pack.event.event_id}/${guild}/`;}
  playerKey(guild,user) {return `${this.prefix(guild)}players/${user}`;}
  async read(key) {return this.store.getWithMetadata(key,{type:"json",consistency:"strong"});}
  async mutate(key,change) {
    for(let attempt=0;attempt<24;attempt++) {
      const old=await this.read(key);
      if(old&&typeof old.etag!=="string") throw new Error("Storage returned no ETag; refusing an unsafe update.");
      const outcome=change(old?structuredClone(old.data):null);
      if(outcome.unchanged) return outcome.result;
      const result=await this.store.setJSON(key,outcome.value,old?{onlyIfMatch:old.etag}:{onlyIfNew:true});
      if(result.modified) return outcome.result;
      if(this.backoff) await sleep(Math.min(100,5*(attempt+1)));
    }
    throw new GameError("busy","The workshop is busy. Check My progress, then try again shortly.");
  }
  async meta(guild) {
    return this.mutate(`${this.prefix(guild)}settings`,(old)=>{
      if(old&&old.fingerprint!==fingerprint) throw new GameError("rules_changed","The word pack changed after games were saved. Restore the original pack or use a new event ID.");
      const value=old||{fingerprint,paused:false};return {value,result:value,unchanged:!!old};
    });
  }
  async setPaused(guild,paused,requestId) {
    await this.meta(guild);
    return this.mutate(`${this.prefix(guild)}settings`,(value)=>{
      value.controls||=[];
      if(requestId&&value.controls.includes(requestId)) return {unchanged:true,result:value.paused};
      value.paused=paused;if(requestId)value.controls=[...value.controls.slice(-199),requestId];return {value,result:paused};
    });
  }
  async player(guild,user) {
    const [current,legacy]=await Promise.all([this.read(this.playerKey(guild,user)),this.read(`${this.legacyPrefix(guild)}players/${user}`)]);
    return mergeLegacy(current?.data||emptyPlayer(user),legacy?.data);
  }
  async players(guild) {
    const keys=[];
    for(const prefix of [this.prefix(guild),this.legacyPrefix(guild)]) {
      for await(const page of this.store.list({prefix:`${prefix}players/`,paginate:true})) for(const entry of page.blobs)keys.push(entry.key);
    }
    const current=new Map(),legacy=new Map();
    for(let i=0;i<keys.length;i+=16) {
      const batch=await Promise.all(keys.slice(i,i+16).map((key)=>this.read(key)));
      for(const item of batch) if(item?.data) (item.data.schema===2?current:legacy).set(item.data.user,item.data);
    }
    const users=new Set([...current.keys(),...legacy.keys()]);
    return [...users].map((user)=>mergeLegacy(current.get(user)||emptyPlayer(user),legacy.get(user)));
  }
  async claimPost(guild,key,now) {
    const owner=randomUUID(),storageKey=`${this.prefix(guild)}posts/${key}`;
    const state=await this.mutate(storageKey,(old)=>{
      if(old?.leaseUntil>now.getTime())return {unchanged:true,result:null};
      const value={...(old||{}),owner,leaseUntil:now.getTime()+120000};return {value,result:value};
    });
    return state?{...state,key:storageKey}:null;
  }
  async finishPost(claim,fields={}) {
    return this.mutate(claim.key,(old)=>{
      if(!old||old.owner!==claim.owner)throw new GameError("lease","Another publisher took over. Try again shortly.");
      const value={...old,...fields,leaseUntil:0};return {value,result:value};
    });
  }
  async postState(guild,key) {return (await this.read(`${this.prefix(guild)}posts/${key}`))?.data;}
}

export class Game {
  constructor(repo,{clock=()=>new Date(),cooldown=2,pick=(length)=>randomInt(length)}={}) {
    this.repo=repo;this.clock=clock;this.cooldown=cooldown;this.pick=pick;
  }
  async seed(guild,user) {
    const player=await this.repo.player(guild,user);
    if(player.fingerprint!==fingerprint)throw new GameError("rules_changed","Saved game data does not match the current word pack.");
    return player;
  }
  async ensurePlaying(guild) {
    if((await this.repo.meta(guild)).paused)throw new GameError("paused","The host has paused the word game. No guess was used.");
  }
  async start({guild,user,name,requestId}) {
    await this.ensurePlaying(guild);
    const seed=await this.seed(guild,user),now=this.clock();
    return this.repo.mutate(this.repo.playerKey(guild,user),(old)=>{
      const player=hydrate(old,seed),cached=replay(player,requestId,"start");
      if(cached)return {unchanged:true,result:cached};
      if(player.active)player.history=[...player.history.slice(-19),{...player.active,abandoned:!player.active.closed}];
      const all=pack.puzzles.map((p)=>p.day);
      let available=all.filter((id)=>!player.seen.includes(id));
      if(!available.length){player.seen=[];available=all.filter((id)=>id!==player.active?.puzzleId);}
      const puzzleId=available[this.pick(available.length)];
      const round={id:randomUUID(),number:player.roundsStarted+1,puzzleId,hintCount:1,guesses:[],bestHeat:0,roundPoints:0,solved:false,closed:false,started:now.toISOString()};
      player.active=round;player.roundsStarted++;player.seen.push(puzzleId);player.name=String(name).slice(0,80);
      remember(player,requestId,"start",round);return {value:player,result:round};
    });
  }
  async submit({guild,user,name,text,requestId,expectedRound}) {
    validateGuess(text);
    await this.ensurePlaying(guild);
    const seed=await this.seed(guild,user),now=this.clock(),target=expectedRound||seed.active?.id;
    return this.repo.mutate(this.repo.playerKey(guild,user),(old)=>{
      const player=hydrate(old,seed),cached=replay(player,requestId,"guess");
      if(cached)return {unchanged:true,result:{...cached,replayed:true}};
      const round=player.active;
      if(!round)throw new GameError("no_round","Use /play to start a fresh game first. No guess was used.");
      if(round.id!==target)throw new GameError("expired","That form belongs to an earlier game. Open your current game with /guess. No guess was used.");
      if(round.closed)throw new GameError("finished","That game is finished. Use /play for a fresh word and five new guesses.");
      const score=evaluate(round.puzzleId,text);
      if(round.guesses.some((g)=>g.normalized===score.normalized))throw new GameError("duplicate","You already tried that word in this game. No guess was used.");
      if(player.lastGuessAt&&now.getTime()-Date.parse(player.lastGuessAt)<this.cooldown*1000)throw new GameError("cooldown","Give the thermometer a moment. No guess was used.");
      const bestHeat=Math.max(round.bestHeat,score.heat),roundPoints=bestHeat*10+(score.solved?500:0);
      const oldScore=player.ledger[round.puzzleId]?.points||0,points=Math.max(oldScore,roundPoints),delta=points-oldScore;
      player.ledger[round.puzzleId]={points,heat:Math.max(player.ledger[round.puzzleId]?.heat||0,bestHeat),solved:score.solved||!!player.ledger[round.puzzleId]?.solved};
      const receipt={...score,guess:text.trim(),roundId:round.id,puzzleId:round.puzzleId,number:round.number,
        attempts:round.guesses.length+1,bestHeat,roundPoints,points,delta,previousHeat:round.guesses.at(-1)?.heat??null,created:now.toISOString()};
      round.guesses.push(receipt);Object.assign(round,{bestHeat,roundPoints,solved:score.solved,closed:score.solved||round.guesses.length===5});
      if(round.closed)round.ended=now.toISOString();
      player.newAttempts++;player.name=String(name).slice(0,80);player.lastGuessAt=now.toISOString();
      receipt.seasonPoints=totals(player).points;
      remember(player,requestId,"guess",receipt);return {value:player,result:receipt};
    });
  }
  async hint({guild,user,requestId,expectedRound}) {
    const seed=await this.seed(guild,user);
    return this.repo.mutate(this.repo.playerKey(guild,user),(old)=>{
      const player=hydrate(old,seed),cached=replay(player,requestId,"hint");
      if(cached)return {unchanged:true,result:cached};
      const round=player.active;
      if(!round)throw new GameError("no_round","Use /play to start a game first.");
      if(expectedRound&&round.id!==expectedRound)throw new GameError("expired","Those hints belong to an earlier game. Use /guess to open the current one.");
      round.hintCount=Math.min(3,round.hintCount+1);
      remember(player,requestId,"hint",round);return {value:player,result:round};
    });
  }
  async board(guild) {
    if(!revealed(this.clock()))throw new GameError("sealed","The Christmas board opens December 25. Use My progress for your own points.");
    await this.repo.meta(guild);
    const rows=(await this.repo.players(guild)).map((p)=>({user:p.user,name:p.name,...totals(p)}));
    rows.sort((a,b)=>b.points-a.points||b.solves-a.solves||a.user.localeCompare(b.user));
    let previous="",rank=0;
    return rows.map((row,i)=>{const key=`${row.points}/${row.solves}`;if(key!==previous)rank=i+1;previous=key;return {...row,rank};});
  }
}
