const option=(type,name,description,extra={})=>({type,name,description,...extra});
export const commands=[
  {name:"play",description:"Open today's private Christmas Guessathon panel."},
  {name:"guess",description:"Make a private guess. Five guesses per member per day.",options:[option(3,"word","Optional word or short phrase. Leave blank for a private form.",{max_length:64})]},
  {name:"hint",description:"Read the shared hints unlocked so far. Always free."},
  {name:"jollyscore",description:"Your private game points and today's guess history."},
  {name:"leaderboard",description:"Christmas Day board. Sealed until December 25.",options:[option(5,"file","Include the full final board CSV.")]},
  {name:"share",description:"Get a spoiler-free color card to copy into chat."},
  {name:"yesterday",description:"Read the answer to the latest finished puzzle."},
  {name:"jollyhelp",description:"Game rules and Jolly Bot commands."},
  {name:"jolly",description:"Festive lines, secret elf memos and pictures. No points.",options:[option(3,"mood","Pick some festive chaos.",{choices:[{name:"Festive",value:"festive"},{name:"Classified elf memo",value:"secret"},{name:"Random jolly image",value:"image"}]})]},
  {name:"jollyart",description:"Christmas pictures drawn with text. No points.",options:[option(3,"picture","What should Jolly Bot draw?",{choices:["tree","snowman","gift","sleigh"].map((value)=>({name:value,value}))})]},
  {name:"jollyadmin",description:"Host controls. Requires Manage Server.",default_member_permissions:"32",options:[
    option(1,"panel","Publish or refresh the official game panel."),
    option(1,"status","Verify channels, storage, local time and game state."),
    option(1,"pause","Pause new guesses without resetting progress."),
    option(1,"resume","Resume play without resetting progress."),
    option(1,"preview","HOST SPOILERS: test a puzzle privately without changing scores.",{options:[option(4,"day","Puzzle day 1-15.",{required:true,min_value:1,max_value:15}),option(3,"word","Optional test guess.",{max_length:64})]}),
    option(1,"export","Export the final board after December 25."),
  ]},
].map((command)=>({type:1,...command}));
