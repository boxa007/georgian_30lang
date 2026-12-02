const fs=require('fs');
eval(fs.readFileSync(__dirname+'/common.js','utf8')+';global.H={aiBody2,parseJson,uiOk,LANGS};');
const cmd=process.argv[2];
if(cmd==='body'){const [lang,mode]=process.argv.slice(3);console.log(JSON.stringify(H.aiBody2({lang,mode,title:'',story:'',need_texts:false,need_set:false,need_ui:true})));}
if(cmd==='check'){const [lang,mode]=process.argv.slice(3);const ui=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(H.uiOk(lang,mode,ui)));}
if(cmd==='langs'){console.log(JSON.stringify(Object.keys(H.LANGS)));}
