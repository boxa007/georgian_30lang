const fs=require('fs');
eval(fs.readFileSync(__dirname+'/common.js','utf8')+';global.H={aiBody2,parseJson,textsOk,uiOk,parseSets,cleanSet,scriptOk,normLang,EN_UI,UI_KEYS,LANGS};');
const st=JSON.parse(fs.readFileSync(__dirname+'/stories.json'));
const args=JSON.parse(process.argv[2]);
const out=args.map(a=>{const s=st[a.src][a.i||0];return H.aiBody2({lang:a.lang,mode:a.mode,title:s.title,story:s.story,need_texts:true,need_set:a.set,need_ui:a.ui});});
console.log(JSON.stringify(out));
