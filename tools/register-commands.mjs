import { config } from "../lib/config.mjs";
import { commands } from "../lib/commands.mjs";
import { Discord } from "../lib/discord.mjs";

try {
  const settings=config(),discord=new Discord(settings);
  for (const id of new Set([settings.gameChannel,settings.announcementChannel])) {
    const channel=await discord.channel(id);
    if (channel.guild_id!==settings.guildId) throw new Error("GUILD_ID and channel IDs do not belong to the same server.");
  }
  const response=await fetch(`https://discord.com/api/v10/applications/${settings.applicationId}/guilds/${settings.guildId}/commands`,{
    method:"PUT",headers:{authorization:`Bot ${settings.token}`,"content-type":"application/json"},body:JSON.stringify(commands),signal:AbortSignal.timeout(15000),
  });
  if (!response.ok) {
    const error=await response.json().catch(()=>({}));
    throw new Error(`Registration returned HTTP ${response.status}${error.code?` / Discord code ${error.code}`:""}. Check your application ID, token, server ID and bot installation.`);
  }
  const result=await response.json();
  console.log(`Registered ${result.length} Jolly Bot commands in server ${settings.guildId}.`);
  console.log(`Official game and reveal channel: ${settings.gameChannel}`);
  console.log("The registration task is finished. Netlify now handles commands; keep no local process running.");
} catch(error) {
  console.error(error.message);
  process.exitCode=1;
}
