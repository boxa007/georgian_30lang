const cats={};const add=(k,s)=>{cats[k]=cats[k]||{n:0,b:0};cats[k].n++;cats[k].b+=Number(s)||0;};
for(const i of $input.all()){const j=i.json;if(j.type!=='-')continue;const n=String(j.name);
 let c='other';
 if(/-\d+x\d+\.(jpe?g|png|webp|gif)$/i.test(n)) c=/^text-to-image-/.test(n)?'t2i copies -WxH':'copies -WxH';
 else if(/-scaled\.(jpe?g|png|webp)$/i.test(n)) c='-scaled';
 else if(/^text-to-image-.*\.png$/i.test(n)) c='t2i cards';
 else if(/\.(jpe?g|png|webp|gif)$/i.test(n)) c='images (originals)';
 else c='other: '+(n.split('.').pop()||'').toLowerCase().slice(0,6);
 add(c,j.size);}
return [{json:{cats}}];
