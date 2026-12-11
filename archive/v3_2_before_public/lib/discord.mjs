const API="https://discord.com/api/v10";
const sleep=(ms)=>new Promise((resolve)=>setTimeout(resolve,ms));
export class DiscordError extends Error {
  constructor(status,code) { super(`Discord API returned HTTP ${status}${code?` (code ${code})`:""}.`);this.status=status;this.code=code; }
}
export class Discord {
  constructor(settings,{fetcher=fetch,wait=sleep}={}) { this.settings=settings;this.fetcher=fetcher;this.wait=wait; }
  async request(method,path,data,files=[],{webhook=false,ackRace=false}={}) {
    for (let attempt=0;attempt<6;attempt++) {
      const headers={};
      if (!webhook) headers.authorization=`Bot ${this.settings.token}`;
      let body;
      if (data) {
        const payload={...data,allowed_mentions:{parse:[]}};
        if (files.length) {
          const form=new FormData();
          payload.attachments=files.map((file,i)=>({id:i,filename:file.name}));
          form.set("payload_json",JSON.stringify(payload));
          files.forEach((file,i)=>form.set(`files[${i}]`,new Blob([file.content],{type:file.type||"text/plain"}),file.name));
          body=form;
        } else {headers["content-type"]="application/json";body=JSON.stringify(payload);}
      }
      const response=await this.fetcher(`${API}${path}`,{method,headers,body,signal:AbortSignal.timeout(12000)});
      if (response.status===204) return null;
      const result=await response.json().catch(()=>({}));
      if (response.ok) return result;
      if (attempt<5&&(response.status===429||response.status>=500||ackRace&&response.status===404)) {
        await this.wait(response.status===429?Math.min(5000,Math.max(100,Number(result.retry_after||1)*1000)):Math.min(2000,250*(attempt+1)));
        continue;
      }
      throw new DiscordError(response.status,result.code);
    }
  }
  editOriginal(interaction,data,files=[]) { return this.request("PATCH",`/webhooks/${this.settings.applicationId}/${interaction.token}/messages/@original`,data,files,{webhook:true,ackRace:true}); }
  send(channel,data,files=[]) { return this.request("POST",`/channels/${channel}/messages`,data,files); }
  edit(channel,message,data) { return this.request("PATCH",`/channels/${channel}/messages/${message}`,data); }
  async message(channel,message) { try{return await this.request("GET",`/channels/${channel}/messages/${message}`);}catch(error){if(error.status===404)return null;throw error;} }
  recent(channel) { return this.request("GET",`/channels/${channel}/messages?limit=100`); }
  channel(channel) { return this.request("GET",`/channels/${channel}`); }
}
