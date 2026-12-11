// Local integration fixture. This never contacts Discord or a production store.
import http from "node:http";
import { prefixReceiver } from "../lib/prefix.mjs";
import { fixture, FakeDiscord } from "./helpers.mjs";
const f=fixture(),discord=new FakeDiscord(f.settings);
const handler=prefixReceiver({settingsFactory:()=>f.settings,services:()=>({game:f.game,discord})});
const server=http.createServer(async(req,res)=>{
  try{
    if(req.method==="GET"&&req.url==="/_test/state"){
      res.setHeader("content-type","application/json");
      return res.end(JSON.stringify({player:await f.repo.player(f.guild,f.user),sent:discord.sent}));
    }
    const chunks=[];for await(const chunk of req)chunks.push(chunk);
    const request=new Request("http://127.0.0.1"+req.url,{method:req.method,headers:req.headers,
      ...(req.method==="POST"?{body:Buffer.concat(chunks)}:{})});
    const response=await handler(request);res.writeHead(response.status,Object.fromEntries(response.headers));
    res.end(await response.text());
  }catch{res.writeHead(500);res.end("Fixture failed.");}
});
server.listen(0,"127.0.0.1",()=>console.log(JSON.stringify({port:server.address().port})));
for(const signal of ["SIGINT","SIGTERM"])process.on(signal,()=>server.close(()=>process.exit(0)));
