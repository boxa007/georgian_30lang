# Регрессионная СТАТИЧЕСКАЯ проверка концовок (R-69, R-70, TC-52): читает workflow из n8n, ничего не меняет.
# Хвост ПОСТА (cta_part1) — только простой указатель; метод и слово — только в хвосте КОММЕНТАРИЯ (cta_part2).
# python3 endings_static_check.py   -> «ИТОГ: ВСЁ ЧИСТО» (код 0) или список нарушений (код 1)
import sys,json
sys.path.insert(0,'/home/user/ops')
from n8n import req
GEN=['MjMH0iRoOzuJbLej','RVlvOaAwXpwhSfdO','ye78sZ2foRTQTRxd','AkV9gsTV0YiY9MUL','UFUbCEGDuPLCiOq7','mnwSYUVQzXpIdThK','ql9yQ260z7eog26j','RkrZKhEInU523FzO','dSfkltZhLfdK1nhZ','icmNiVYbr8zDUJmX']
NOT_TOUCHED={'q8KMMev2zMuKoJG2':'pruna','N15uCiA6vtuw9ksv':'FB','6BCyUdOypyUznHKu':'FB','6qFITNr3uAcKIMcM':'FB','g3XsxMcRq71wb9LF':'FB','2fhPgOdL6EZ1YLZU':'FB'}   # R-71: не менять без команды
LEGO_CTA='hUxpu7FlNQ5vJlEW'
bad=[]
def chk(ok,wf,what):
    print(('OK   ' if ok else 'FAIL ')+wf+' | '+what)
    if not ok: bad.append(wf+': '+what)
for wid in GEN:
    w=req('GET','/api/v1/workflows/'+wid); nd={n['name']:n for n in w['nodes']}; nm=w['name'][:40]
    sel=nd['Select CTA Variant1']['parameters']['jsCode']
    p=[x for x in nd['Render Story Prompt']['parameters']['assignments']['assignments'] if x['name']=='system_prompt'][0]['value']
    fb=nd['Code in JavaScript2']['parameters']['jsCode']
    chk("name: 'original'" not in sel,nm,'Select: нет категории «original» (старый «Да» в хвосте поста)')
    chk('cta_seed_category: chosenCategory.name' in sel and 'cta_seed_text: chosenText' in sel,nm,'Select: хвост поста = старые категории-указатели')
    chk("cRnd(cPool.post)" not in sel and "'method' + CTA_METHOD" not in sel,nm,'Select: метод НЕ применяется к хвосту поста')
    br=sel[sel.index('const CTA_BRIEF'):sel.index("const CTA_OUT")]
    chk('cta_part1' not in br,nm,'Select: бриф метода только про cta_part2')
    chk('В cta_part1 НЕТ просьб' in p and '=== CTA_PART2' in p and 'ОДИНАКОВЫЕ в cta_part1' not in p,nm,'Промпт: раздельные блоки CTA_PART1 (только указатель) и CTA_PART2 (метод)')
    chk("(w === 'p1' || !kw4Need)" in fb and 'ensureArrow(cta1, undefined)' in fb,nm,'Запасной хвост поста всегда нейтральный, стрелка есть')
w=req('GET','/api/v1/workflows/'+LEGO_CTA); nd={n['name']:n for n in w['nodes']}
sel=nd['CTA Select']['parameters']['jsCode']; di=nd['Da Input']['parameters']['jsCode']; co=nd['CTA Out']['parameters']['jsCode']
chk("name: 'original'" not in sel and 'cta_seed_category: chosenCategory.name' in sel,'LEGO cta.da','CTA Select: хвост поста = старые категории')
chk("original" not in di and 'В cta_part1 НЕТ просьб' in di,'LEGO cta.da','Da Input: правила поста/комментария разделены')
chk("((which === 1 || !kwNeed) ? NEUTRAL : KWFB)" in co,'LEGO cta.da','CTA Out: запасной хвост поста нейтральный')
print('— не менять без команды (R-71): сверьте updatedAt вручную, ожидаемые на 02.12:')
for k,v in NOT_TOUCHED.items():
    u=req('GET','/api/v1/workflows/'+k)['updatedAt']; print('   ',v,k,u)
print('ИТОГ:','ВСЁ ЧИСТО' if not bad else 'НАРУШЕНИЙ %d'%len(bad))
for b in bad: print('  -',b)
sys.exit(1 if bad else 0)
