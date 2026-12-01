import sys,json,re,threading
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import lunax
from llm import LLM,text
P=json.load(open('/home/user/ops/lunax3_prompts.json'))
NAME={'georgian':'грузинский (ქართული ენა, Georgian). Пиши только грузинским алфавитом (მხედრული)','hungerian':'венгерский (magyar nyelv, Hungarian)'}
TAIL={'georgian':'\n\n=== ПОСЛЕДНЕЕ НАПОМИНАНИЕ О ЯЗЫКЕ ===\nКаждое слово во всех полях — только на грузинском языке, грузинским алфавитом. Ни одного слова кириллицей или латиницей, никаких пометок вида «Georgian». Перед ответом перечитай каждый абзац: если в нём есть не грузинское слово, перепиши абзац по-грузински.',
      'hungerian':'\n\n=== ПОСЛЕДНЕЕ НАПОМИНАНИЕ О ЯЗЫКЕ ===\nКаждое слово во всех полях — только на венгерском языке (magyar). Ни одного слова кириллицей, ни одного слова на другом языке. Перед ответом перечитай каждый абзац: если в нём есть не венгерское слово, перепиши абзац по-венгерски.'}
def fixed(lang):
    s=P[lang]['system'].replace('ЯЗЫК ВЫВОДА: '+lang,'ЯЗЫК ВЫВОДА: '+NAME[lang]).replace('ЯЗЫКЕ ВЫВОДА ('+lang+')','ЯЗЫКЕ ВЫВОДА ('+NAME[lang].split(' (')[0]+')')
    return s
def mix(lang,s):
    c=len(re.findall(r'[А-Яа-яЁё]',s)); g=len(re.findall(r'[Ⴀ-ჿ]',s)); l=len(re.findall(r'[A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű]',s))
    f={'georgian':c+l,'hungerian':c+g}[lang]; return 100*f/max(1,c+g+l)
res={}
def go(L,lang,i,variant):
    sysp=fixed(lang)+lunax.LEN+(TAIL[lang] if variant=='B' else '')
    r=L.call(lunax.body('gpt-6-luna',sysp,P[lang]['user'],lunax.SCHEMA)); res[f'{lang}|{variant}#{i}']=r
with LLM() as L:
    th=[threading.Thread(target=go,args=(L,lang,i,v)) for lang in ['georgian','hungerian'] for v in ['A','B'] for i in (1,2,3)]
    [t.start() for t in th]; [t.join() for t in th]
json.dump(res,open('/home/user/ops/langfix_raw.json','w'),ensure_ascii=False)
for k in sorted(res):
    t=text(res[k]); lang=k.split('|')[0]
    if not t: print(k,'ERR',str(res[k])[:200]); continue
    j=json.loads(t); s=' '.join(str(v) for v in j.values())
    print(f"{k:16} чужих букв {mix(lang,s):5.2f}%  слов {sum(len(j[p].split()) for p in ['part1','part2','part3','part4'])}  'Georgian' в тексте: {s.count('Georgian')}")
