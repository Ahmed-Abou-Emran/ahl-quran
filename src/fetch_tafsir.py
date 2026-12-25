import json,urllib.request,time,re,html,os
def get(u):
    for i in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'}),timeout=40))
        except Exception as e: err=e; time.sleep(2*(i+1))
    raise err
def clean(t):
    t=re.sub(r'<br\s*/?>|</p>|</h\d>|</div>','\n',t); t=re.sub(r'<[^>]+>','',t); t=html.unescape(t).replace('\u200f','').replace('\xa0',' ')
    t=re.sub(r'[ \t]+',' ',t); return re.sub(r'\s*\n\s*','\n',t).strip()
Q=json.load(open('../ahl-quran/data/quran.json'))['s']
for tid,nm in((91,'saadi'),(14,'ibnkathir')):
    out={}
    for s in range(1,115):
        f=f'raw/{tid}-{s}.json'
        if os.path.exists(f): rows=json.load(open(f))
        else:
            rows=[];p=1
            while p:
                d=get(f'https://api.quran.com/api/v4/tafsirs/{tid}/by_chapter/{s}?per_page=50&page={p}'); rows+=d['tafsirs']; p=d.get('pagination',{}).get('next_page'); time.sleep(.5)
            json.dump(rows,open(f,'w'),ensure_ascii=False)
        T={r['verse_key']:clean(r['text'] or '') for r in rows}; root=None
        for a in range(1,len(Q[s-1][1])+1):
            k=f'{s}:{a}'; t=T.get(k,'')
            if t and (root is None or t!=out[root]): out[k]=t; root=k
            elif root: out[k]='@'+root
    json.dump(out,open(f'tafsir/{nm}.json','w'),ensure_ascii=False,indent=0); print(nm,len(out),sum(v[0]!='@' for v in out.values()),flush=True)
