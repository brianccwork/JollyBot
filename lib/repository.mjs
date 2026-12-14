import { randomUUID, randomInt } from "node:crypto";
import { GameError, pack, fingerprint, compatibleFingerprint, revealed } from "./config.mjs";
import hints from "../data/hints.json" with { type: "json" };
import { evaluate, validateGuess } from "./heat.mjs";

const sleep=(ms)=>new Promise((resolve)=>setTimeout(resolve,ms));
export const PLAY_ID=`jolly-play-${pack.event.event_id}`;
function emptyPlayer(user){return {schema:2,fingerprint,user,name:"",ledger:{},active:null,history:[],seen:[],events:[],roundsStarted:0,newAttempts:0,legacyAttempts:0};}
function mergeLegacy(player,legacy){
  const value=structuredClone(player);
  if(!legacy?.days)return value;
  value.legacyAttempts=0;
  for(const [id,day]of Object.entries(legacy.days)){
    value.legacyAttempts+=(day.guesses||[]).length;
    if(!value.ledger[id]||day.points>value.ledger[id].points)value.ledger[id]={points:day.points,heat:day.bestHeat,solved:!!day.solved};
  }
  if(!value.name)value.name=legacy.name||"Jolly member";
  return value;
}
export function totals(player){const entries=Object.values(player.ledger||{});return {points:entries.reduce((n,x)=>n+x.points,0),solves:entries.filter((x)=>x.solved).length,attempts:(player.newAttempts||0)+(player.legacyAttempts||0),words:entries.length,rounds:player.roundsStarted||0};}
function remember(player,id,type,result){player.events=[...(player.events||[]).slice(-255),{id,type,result:structuredClone(result)}];}
function replay(player,id,type){const entry=player.events?.find((e)=>e.id===id);if(entry&&entry.type!==type)throw new GameError("interaction","This request belongs to another action.");return entry?.result;}
function hydrate(old,seed){const p=structuredClone(old||seed);for(const [id,s]of Object.entries(seed.ledger))if(!p.ledger[id]||s.points>p.ledger[id].points)p.ledger[id]=s;p.legacyAttempts=seed.legacyAttempts;p.fingerprint=fingerprint;return p;}

export class Repository{
  constructor(store,{backoff=true}={}){this.store=store;this.backoff=backoff;}
  prefix(guild){return `${PLAY_ID}/${guild}/`;}
  legacyPrefix(guild){return `${pack.event.event_id}/${guild}/`;}
  playerKey(guild,user){return `${this.prefix(guild)}players/${user}`;}
  async read(key){return this.store.getWithMetadata(key,{type:"json",consistency:"strong"});}
  async mutate(key,change){
    for(let attempt=0;attempt<32;attempt++){
      const old=await this.read(key);
      if(old&&typeof old.etag!=="string")throw new Error("Storage returned no ETag; refusing an unsafe update.");
      const outcome=await change(old?structuredClone(old.data):null);
      if(outcome.unchanged)return outcome.result;
      const result=await this.store.setJSON(key,outcome.value,old?{onlyIfMatch:old.etag}:{onlyIfNew:true});
      if(result.modified)return outcome.result;
      if(this.backoff)await sleep(Math.min(100,5*(attempt+1)));
    }
    throw new GameError("busy","The workshop is busy. Type !guess to reopen your game, then try again.");
  }
  async meta(guild){return this.mutate(`${this.prefix(guild)}settings`,(old)=>{
    if(old&&!compatibleFingerprint(old.fingerprint))throw new GameError("rules_changed","Saved games use an unknown word pack. Restore its matching files before continuing.");
    const value={...(old||{paused:false}),fingerprint};return {value,result:value,unchanged:old?.fingerprint===fingerprint};
  });}
  async setPaused(guild,paused,requestId){await this.meta(guild);return this.mutate(`${this.prefix(guild)}settings`,(value)=>{value.controls||=[];if(requestId&&value.controls.includes(requestId))return {unchanged:true,result:value.paused};value.paused=paused;if(requestId)value.controls=[...value.controls.slice(-199),requestId];return {value,result:paused};});}
  async player(guild,user){const [current,legacy]=await Promise.all([this.read(this.playerKey(guild,user)),this.read(`${this.legacyPrefix(guild)}players/${user}`)]);return mergeLegacy(current?.data||emptyPlayer(user),legacy?.data);}
  async players(guild){
    const keys=[];for(const prefix of [this.prefix(guild),this.legacyPrefix(guild)])for await(const page of this.store.list({prefix:`${prefix}players/`,paginate:true}))for(const entry of page.blobs)keys.push(entry.key);
    const current=new Map(),legacy=new Map();
    for(let i=0;i<keys.length;i+=16){const batch=await Promise.all(keys.slice(i,i+16).map((key)=>this.read(key)));for(const item of batch)if(item?.data)(item.data.schema===2?current:legacy).set(item.data.user,item.data);}
    return [...new Set([...current.keys(),...legacy.keys()])].map((user)=>mergeLegacy(current.get(user)||emptyPlayer(user),legacy.get(user)));
  }
  async claimPost(guild,key,now){
    const owner=randomUUID(),storageKey=`${this.prefix(guild)}posts/${key}`;
    const state=await this.mutate(storageKey,(old)=>{if(old?.leaseUntil>now.getTime())return {unchanged:true,result:null};const value={...(old||{}),owner,leaseUntil:now.getTime()+120000};return {value,result:value};});
    return state?{...state,key:storageKey}:null;
  }
  async finishPost(claim,fields={}){return this.mutate(claim.key,(old)=>{if(!old||old.owner!==claim.owner)throw new GameError("lease","Another request is already processing. Try again shortly.");const value={...old,...fields,leaseUntil:0};return {value,result:value};});}
  async postState(guild,key){return (await this.read(`${this.prefix(guild)}posts/${key}`))?.data;}
  async assignment(guild,user){return (await this.read(`${this.prefix(guild)}active-words`))?.data?.assignments?.[user]||null;}
  async reserveWord({guild,user,name,requestId,seed,pick,now,preferredRound=null}){
    return this.mutate(`${this.prefix(guild)}active-words`,(old)=>{
      const value=old||{sequence:0,assignments:{}},own=value.assignments[user];
      if(own?.requestId===requestId||preferredRound&&own?.round.id===preferredRound.id)return {unchanged:true,result:own};
      const taken=new Set(Object.entries(value.assignments).filter(([id])=>id!==user).map(([,a])=>a.round.puzzleId));
      let puzzleId;
      if(preferredRound){puzzleId=preferredRound.puzzleId;if(taken.has(puzzleId))throw new GameError("word_busy","Your paused word is in another game right now. Try !guess later, or !play for a new word. Your points are safe.");}
      else{
        const free=pack.puzzles.map((p)=>p.day).filter((id)=>!taken.has(id)&&id!==(own?.round.puzzleId||seed.active?.puzzleId));
        let candidates=free.filter((id)=>!seed.seen.includes(id));if(!candidates.length)candidates=free;
        if(!candidates.length)throw new GameError("full","All 100 Christmas words are currently in play. Finish an existing round or try again shortly.");
        puzzleId=candidates[pick(candidates.length)];
      }
      value.sequence++;
      const round=preferredRound?{...preferredRound}:{id:randomUUID(),number:Math.max(seed.roundsStarted,own?.round.number||0)+1,puzzleId,guesses:[],bestHeat:0,roundPoints:0,solved:false,closed:false,started:now.toISOString()};
      Object.assign(round,{ownerId:user,ownerName:String(name||seed.name||"Jolly member").slice(0,80),sequence:value.sequence});delete round.hintCount;
      const allocation={requestId,sequence:value.sequence,round};value.assignments[user]=allocation;return {value,result:allocation};
    });
  }
  async releaseWord(guild,user,roundId){return this.mutate(`${this.prefix(guild)}active-words`,(old)=>{if(!old||old.assignments[user]?.round.id!==roundId)return {unchanged:true,result:false};delete old.assignments[user];return {value:old,result:true};});}
}

export class Game{
  constructor(repo,{clock=()=>new Date(),cooldown=2,pick=(length)=>randomInt(length)}={}){this.repo=repo;this.clock=clock;this.cooldown=cooldown;this.pick=pick;}
  async seed(guild,user){const player=await this.repo.player(guild,user);if(!compatibleFingerprint(player.fingerprint))throw new GameError("rules_changed","Saved games do not match the current word pack.");player.fingerprint=fingerprint;return player;}
  async ensurePlaying(guild){if((await this.repo.meta(guild)).paused)throw new GameError("paused","The host has paused the word game. No guess was used.");}
  async commitRound({guild,user,name,requestId,seed,allocation}){
    const round=await this.repo.mutate(this.repo.playerKey(guild,user),(old)=>{
      const player=hydrate(old,seed),cached=replay(player,requestId,"start");if(cached)return {unchanged:true,result:cached};
      if(player.active?.id===allocation.round.id){Object.assign(player.active,{ownerId:user,ownerName:name||player.name,sequence:allocation.sequence});delete player.active.hintCount;return {value:player,result:player.active};}
      if((player.active?.sequence||0)>allocation.sequence)throw new GameError("expired","A newer game already started. Type !guess to reopen it.");
      if(player.active)player.history=[...player.history.slice(-19),{...player.active,abandoned:!player.active.closed}];
      if(player.seen.length>=pack.puzzles.length)player.seen=[];
      player.active=structuredClone(allocation.round);player.roundsStarted=Math.max(player.roundsStarted,allocation.round.number);player.seen=[...new Set([...player.seen,allocation.round.puzzleId])];player.name=String(name||player.name).slice(0,80);
      remember(player,requestId,"start",player.active);return {value:player,result:player.active};
    });
    if((await this.repo.assignment(guild,user))?.round.id!==round.id)throw new GameError("expired","A newer game has started. Type !guess to reopen it.");
    return round;
  }
  async start({guild,user,name,requestId}){
    await this.ensurePlaying(guild);const seed=await this.seed(guild,user),cached=replay(seed,requestId,"start");if(cached)return cached;
    const allocation=await this.repo.reserveWord({guild,user,name,requestId,seed,pick:this.pick,now:this.clock()});
    return this.commitRound({guild,user,name,requestId,seed,allocation});
  }
  async resume({guild,user,name}){
    const seed=await this.seed(guild,user),allocation=await this.repo.assignment(guild,user);
    if(seed.active?.closed&&(!allocation||allocation.round.id===seed.active.id)){await this.repo.releaseWord(guild,user,seed.active.id);return {...seed.active,ownerId:user,ownerName:name||seed.name};}
    if(allocation){if(seed.active?.id===allocation.round.id)return {...seed.active,ownerId:user,ownerName:name||seed.name};return this.commitRound({guild,user,name,requestId:allocation.requestId,seed,allocation});}
    if(!seed.active)throw new GameError("no_round","Type !play to start a game first.");
    const reserved=await this.repo.reserveWord({guild,user,name,requestId:`resume:${seed.active.id}`,seed,pick:this.pick,now:this.clock(),preferredRound:seed.active});
    return this.commitRound({guild,user,name,requestId:reserved.requestId,seed,allocation:reserved});
  }
  async hint({guild,user,name,requestId,expectedRound}){
    await this.ensurePlaying(guild);
    const seed=await this.seed(guild,user),cached=replay(seed,requestId,"hint");
    if(cached)return cached;
    const resumed=await this.resume({guild,user,name}),target=expectedRound||resumed.id;
    return this.repo.mutate(this.repo.playerKey(guild,user),async(old)=>{
      const player=hydrate(old,seed),again=replay(player,requestId,"hint");
      if(again)return {unchanged:true,result:again};
      const round=player.active;
      if(!round||round.id!==target)
        throw new GameError("expired","That game is no longer active. Type !guess to reopen your game.");
      if(round.closed)throw new GameError("finished","That game is finished. Type !play for another word.");
      if((await this.repo.assignment(guild,user))?.round.id!==round.id)throw new GameError("expired","That game is no longer active. Type !guess to reopen your game.");
      if(round.hintUsed)return {unchanged:true,result:round};
      round.hintUsed=true;
      round.hintText=hints[round.puzzleId-1];
      remember(player,requestId,"hint",round);
      return {value:player,result:round};
    });
  }
  async submit({guild,user,name,text,requestId,expectedRound}){
    validateGuess(text);await this.ensurePlaying(guild);
    const seed=await this.seed(guild,user),now=this.clock(),cached=replay(seed,requestId,"guess");
    if(cached){if(cached.solved||cached.attempts===5)await this.repo.releaseWord(guild,user,cached.roundId);return {...cached,replayed:true};}
    const resumed=await this.resume({guild,user,name}),target=expectedRound||resumed.id;
    const receipt=await this.repo.mutate(this.repo.playerKey(guild,user),async(old)=>{
      const player=hydrate(old,seed),again=replay(player,requestId,"guess");if(again)return {unchanged:true,result:{...again,replayed:true}};
      const round=player.active;
      if(!round)throw new GameError("no_round","Type !play to start a game first. No guess was used.");
      if(round.id!==target)throw new GameError("expired","That form belongs to an earlier game. Type !guess to reopen your round. No guess was used.");
      if(round.closed)throw new GameError("finished","That game is finished. Type !play for a new word and five new guesses.");
      if((await this.repo.assignment(guild,user))?.round.id!==round.id)throw new GameError("expired","A new game is opening. Type !guess to reopen it. No guess was used.");
      const score=evaluate(round.puzzleId,text);
      if(round.guesses.some((g)=>g.normalized===score.normalized))throw new GameError("duplicate","You already tried that word in this game. No guess was used.");
      if(player.lastGuessAt&&now.getTime()-Date.parse(player.lastGuessAt)<this.cooldown*1000)throw new GameError("cooldown","Give the thermometer a moment. No guess was used.");
      const bestHeat=Math.max(round.bestHeat,score.heat),roundPoints=bestHeat*pack.event.points_per_heat+(score.solved?pack.event.solve_bonus:0);
      const oldScore=player.ledger[round.puzzleId]?.points||0,points=Math.max(oldScore,roundPoints),delta=points-oldScore;
      player.ledger[round.puzzleId]={points,heat:Math.max(player.ledger[round.puzzleId]?.heat||0,bestHeat),solved:score.solved||!!player.ledger[round.puzzleId]?.solved};
      const result={...score,ownerId:user,ownerName:String(name).slice(0,80),guess:text.trim(),roundId:round.id,puzzleId:round.puzzleId,number:round.number,
        attempts:round.guesses.length+1,bestHeat,roundPoints,points,delta,previousHeat:round.guesses.at(-1)?.heat??null,created:now.toISOString()};
      round.guesses.push(result);Object.assign(round,{bestHeat,roundPoints,solved:score.solved,closed:score.solved||round.guesses.length===5});if(round.closed)round.ended=now.toISOString();
      player.newAttempts++;player.name=String(name).slice(0,80);player.lastGuessAt=now.toISOString();result.seasonPoints=totals(player).points;
      remember(player,requestId,"guess",result);return {value:player,result:result};
    });
    if(receipt.solved||receipt.attempts===5)await this.repo.releaseWord(guild,user,receipt.roundId);
    return receipt;
  }
  async board(guild){
    if(!revealed(this.clock()))throw new GameError("sealed","The Christmas board opens December 25. Use !jollyscore for your own points.");
    await this.repo.meta(guild);const rows=(await this.repo.players(guild)).map((p)=>({user:p.user,name:p.name,...totals(p)}));
    rows.sort((a,b)=>b.points-a.points||b.solves-a.solves||a.user.localeCompare(b.user));let previous="",rank=0;
    return rows.map((row,i)=>{const key=`${row.points}/${row.solves}`;if(key!==previous)rank=i+1;previous=key;return {...row,rank};});
  }
}
