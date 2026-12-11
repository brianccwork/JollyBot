const option=(type,name,description,extra={})=>({type,name,description,...extra});
export const commands=[
  {name:"play",description:"Start a fresh private Christmas word game whenever you want. Five guesses per round."},
  {name:"guess",description:"Open your current game or submit a private guess.",options:[option(3,"word","Optional word or short phrase. Leave blank to reopen your current game.",{max_length:64})]},
  {name:"hint",description:"Get the next free clue for your current round. No waiting for a time or day."},
  {name:"jollyscore",description:"Your private game points and current round history."},
  {name:"leaderboard",description:"Christmas Day board. Sealed until December 25.",options:[option(5,"file","Include the full final board CSV.")]},
  {name:"share",description:"Get a spoiler-free color card to copy into chat."},
  {name:"lastgame",description:"Read the answer to your latest completed round."},
  {name:"jollyhelp",description:"Game rules and Jolly Bot commands."},
  {name:"jolly",description:"Festive lines, secret elf memos and pictures. No points.",options:[option(3,"mood","Pick some festive chaos.",{choices:[{name:"Festive",value:"festive"},{name:"Classified elf memo",value:"secret"},{name:"Random jolly image",value:"image"}]})]},
  {name:"jollyart",description:"Christmas pictures drawn with text. No points.",options:[option(3,"picture","What should Jolly Bot draw?",{choices:["tree","snowman","gift","sleigh"].map((value)=>({name:value,value}))})]},
  {name:"jollyadmin",description:"Host controls. Requires Manage Server.",default_member_permissions:"32",options:[
    option(1,"panel","Post an optional game invitation. Games are never posted automatically."),
    option(1,"countdown","Post today's Christmas countdown once."),
    option(1,"status","Verify channels, storage, local time and game state."),
    option(1,"pause","Pause new guesses without resetting progress."),
    option(1,"resume","Resume play without resetting progress."),
    option(1,"preview","HOST SPOILERS: test a word profile privately without changing scores.",{options:[option(4,"day","Word profile number 1-15 (not a calendar day).",{required:true,min_value:1,max_value:15}),option(3,"word","Optional test guess.",{max_length:64})]}),
    option(1,"export","Export the final board after December 25."),
  ]},
].map((command)=>({type:1,...command}));
