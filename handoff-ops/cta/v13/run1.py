from test_api import *
res=[]
LANG_SRC={'ru':'ru','uk':'uk','en':'en','ka':'ka','hu':'hu','pl':'pl'}
for lang,src in LANG_SRC.items():
    s=ST[src][0]
    for mode in ['comments','page']:
        key=f'test/{lang}-{mode}'
        seed(key,lang,s['story'],s['title'],POST if mode=='comments' else None,PAGE)
        hint='ru'  # site setting deliberately different from the article language
        r,t=get(v2req(key,hint,POST if mode=='comments' else '',PAGE))
        r2,t2=get(v2req(key,hint,POST if mode=='comments' else '',PAGE))
        row={'key':key,'t1':t,'t2':t2,'mode':r.get('mode'),'lang':r.get('lang'),'src':r.get('src'),'usage':r.get('usage'),'cost':cost(r.get('usage')),
             'title':r.get('title'),'body':r.get('body'),'n_comments':len(r.get('comments') or []),'comments':r.get('comments'),'set_id':r.get('set_id'),
             'ui_btn':(r.get('ui') or {}).get('btn'),'ui_keys':sorted((r.get('ui') or {}).keys()),
             'second_same_texts':r2.get('title')==r.get('title') and r2.get('body')==r.get('body'),'second_src':r2.get('src'),'second_n':len(r2.get('comments') or [])}
        res.append(row)
        print(json.dumps({k:row[k] for k in ['key','t1','t2','mode','lang','src','cost','n_comments','ui_btn','second_same_texts','second_src','second_n']},ensure_ascii=False))
        print('   ',row['title'],'|',row['body'][:160]); 
        if row['comments']: print('   ',row['comments'])
json.dump(res,open(D+'run1.json','w'),ensure_ascii=False,indent=1)
