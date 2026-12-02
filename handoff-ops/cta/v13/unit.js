const fs=require('fs');eval(fs.readFileSync(__dirname+'/common.js','utf8'));
const cases=[['ka','მადლობა, რომ ბოლომდე წაიკითხეთ Facebook-ზე',true],['ka','მადლობა привет',false],['ka','მადლობა thanks',false],['pl','Dziękujemy za przeczytanie',true],['pl','Dziękujemy спасибо',false],
['ru','Спасибо, что дочитали! Facebook',true],['ru','Спасибо, що дочитали',false],['uk','Дякуємо, що дочитали',true],['uk','Дякуємо, что ы',false],['hu','Köszönjük, hogy végigolvasta',true],['el','Ευχαριστούμε like',false],['en','Thanks — 💗 👇',true]];
let bad=0;for(const [l,s,e] of cases){const r=scriptOk(l,s);if(r!==e){bad++;console.log('FAIL',l,s,r)}}
console.log('scriptOk cases',cases.length,'fail',bad);
console.log('textsOk mixed ka ->',textsOk('ka',{title:'სათაური ტექსტი Привет',body:'მადლობა, რომ ბოლომდე წაიკითხეთ ამბავი და გაგვიზიარეთ აზრი კომენტარებში ახლავე'}));
console.log('textsOk ok ka ->',!!textsOk('ka',{title:'💗 ვის მხარესაა თქვენი გული?',body:'მადლობა, რომ ბოლომდე წაიკითხეთ ამბავი და გაგვიზიარეთ აზრი კომენტარებში ახლავე'}));
console.log('normLang',['russian','hungerian','Georgian','germany','romunian','pt_BR','ka','xx','',null].map(normLang).join(','));
console.log('cleanSet pl with cyr ->',cleanSet('pl',['To jest dobre','спасибо вам','Nie wiem']));
