import { createPublicKey, verify, createHmac, timingSafeEqual } from "node:crypto";

export function verifyDiscord(raw,headers,publicKey,now=Date.now()) {
  const signature=headers.get("x-signature-ed25519"), timestamp=headers.get("x-signature-timestamp");
  if (!/^[a-f0-9]{64}$/i.test(publicKey||"") || !/^[a-f0-9]{128}$/i.test(signature||"") || !/^\d{10,13}$/.test(timestamp||"")) return false;
  const age=now-Number(timestamp)*1000;
  if (age>300000 || age < -30000) return false;
  try {
    const key=createPublicKey({key:Buffer.concat([Buffer.from("302a300506032b6570032100","hex"),Buffer.from(publicKey,"hex")]),format:"der",type:"spki"});
    return verify(null,Buffer.concat([Buffer.from(timestamp),Buffer.from(raw)]),key,Buffer.from(signature,"hex"));
  } catch { return false; }
}

export function memberId(interaction) { return interaction.member?.user?.id || interaction.user?.id; }
export function memberName(interaction) { return interaction.member?.nick || interaction.member?.user?.global_name || interaction.member?.user?.username || "Jolly member"; }
export function hasHostPermission(interaction) {
  try { return (BigInt(interaction.member?.permissions||"0") & (32n|8n))!==0n; } catch { return false; }
}
export function guard(interaction,settings,{admin=false}={}) {
  if (interaction.application_id!==settings.applicationId || interaction.guild_id!==settings.guildId || !memberId(interaction)) return "Use Jolly Bot inside its configured Discord server.";
  if (admin && !hasHostPermission(interaction)) return "Only members with Manage Server can use host controls.";
  if (settings.restrict && !admin && interaction.channel_id!==settings.gameChannel) return `Use the Guessathon in <#${settings.gameChannel}>.`;
  return null;
}

export function verifyChat(raw,headers,token,now=Date.now()){
  const signature=headers.get("x-jolly-chat-signature"),timestamp=headers.get("x-jolly-chat-timestamp");
  if(!token||!/^[a-f0-9]{64}$/i.test(signature||"")||!/^\d{10,13}$/.test(timestamp||""))return false;
  const age=now-Number(timestamp)*1000;if(age>300000||age< -30000)return false;
  const expected=createHmac("sha256",token).update(`${timestamp}.${raw}`).digest();
  return timingSafeEqual(expected,Buffer.from(signature,"hex"));
}
