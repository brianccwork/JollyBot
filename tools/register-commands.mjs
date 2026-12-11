import { pathToFileURL } from "node:url";
import { config } from "../lib/config.mjs";
import { commands, retiredCommands } from "../lib/commands.mjs";
import { Discord } from "../lib/discord.mjs";

export async function register(settings,{discord=new Discord(settings),fetcher=fetch}={}){
  for(const id of new Set([settings.gameChannel,settings.announcementChannel])){
    if((await discord.channel(id)).guild_id!==settings.guildId)throw new Error("GUILD_ID and channel IDs do not belong to the same server.");
  }
  const base="https://discord.com/api/v10/applications/"+settings.applicationId;
  async function request(method,path,body){
    const response=await fetcher(base+path,{method,headers:{authorization:"Bot "+settings.token,"content-type":"application/json"},
      ...(body?{body:JSON.stringify(body)}:{}),signal:AbortSignal.timeout(15000)});
    if(!response.ok)throw new Error("Command registration returned HTTP "+response.status+". Check the application ID, token, server ID and bot installation.");
    return response.status===204?null:response.json();
  }
  const result=await request("PUT","/guilds/"+settings.guildId+"/commands",commands);
  const global=await request("GET","/commands");
  let removed=0;
  for(const command of global){
    if(command.type===1&&retiredCommands.includes(command.name)){
      await request("DELETE","/commands/"+command.id);removed++;
    }
  }
  return {registered:result.length,removed};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    const settings=config(),result=await register(settings);
    console.log("Registered "+result.registered+" host command group. Removed "+result.removed+" old global member commands.");
    console.log("Members now use !play and !guess. Keep the Python worker running for these commands, chat and reactions.");
  }catch(error){console.error(error.message);process.exitCode=1;}
}
