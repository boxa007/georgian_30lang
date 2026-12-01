# usage: iter_gen.py N  -> runs 2 dry generations of row 2545 (russian) through the copy, writes iter2545/itN_a.txt, itN_b.txt
import sys,json,subprocess
n=sys.argv[1]
out=f'/home/user/ops/iter2545/it{n}_raw.json'
subprocess.run(['timeout','1500','python3','/home/user/ops/luna6_dry.py','-','[[2545,"russian"],[2545,"russian"]]',out],capture_output=True)
d=json.load(open(out))
for k,x in zip('ab',d['res']):
    if not isinstance(x,dict) or 'part1' not in x: print(k,'ERR',str(x)[:300]); continue
    open(f'/home/user/ops/iter2545/it{n}_{k}.txt','w').write('\n\n'.join(f'=== {p} ===\n{x[p]}' for p in ['headline','part1','part2','part3','part4']))
    print(k,'слов',[len(x[p].split()) for p in ['part1','part2','part3','part4']],'переносы',x['post_breaks'],x['comment_breaks'],'| H:',x['headline'])
