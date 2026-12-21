"""Build monthly SEC share counts per ticker (2010-2021) by matching Yahoo longName to SEC entityName."""
import json,glob,re,difflib
import pandas as pd
SUF=r'\b(the|inc|incorporated|corp|corporation|co|company|ltd|limited|plc|n\.?v|s\.?a|l\.?p|lp|llc|class [a-z]|new|de)\b'
def norm(s):
    s=re.sub(r'\s*[/\\][a-z]{2,3}[/\\]?\s*$','',s.lower()).replace('&',' and ').replace('-',' ').replace('\\',' ').replace('/',' ');s=s.replace('incorporated','inc');s=re.sub(r'/[a-z]{2,3}/?$','',s);s=re.sub(r"[.,'()]",' ',s);s=re.sub(SUF,' ',s);return ' '.join(s.split())
rows=[]
for f in sorted(glob.glob('/tmp/e5b/sec/*.json')):
    for d in json.load(open(f))['data']:rows.append((d['cik'],d['entityName'],d['end'],d['val']))
sec=pd.DataFrame(rows,columns=['cik','entity','end','shares']).drop_duplicates(['cik','end'])
sec['end']=pd.to_datetime(sec.end)
names=sec.groupby('cik').entity.last();cnt=sec.groupby('cik').size();bynorm={}
for c,n in names.items():bynorm.setdefault(norm(n),[]).append(c)
yahoo={}
for f in glob.glob('/tmp/e5b/raw/*.json'):
    try:m=json.load(open(f))['chart']['result'][0]['meta']
    except Exception:continue
    yahoo[f.split('/')[-1][:-5]]=m.get('longName') or m.get('shortName') or ''
match={};how={}
keys=list(bynorm)
for t,n in yahoo.items():
    k=norm(n)
    if k in bynorm:match[t]=max(bynorm[k],key=lambda c:cnt[c]);how[t]='exact'
    else:
        c=difflib.get_close_matches(k,keys,n=1,cutoff=.9)
        if c:match[t]=max(bynorm[c[0]],key=lambda c:cnt[c]);how[t]='fuzzy'
print(len(yahoo),'yahoo names',len(match),'matched',sum(v=='fuzzy' for v in how.values()),'fuzzy')
json.dump({'match':match,'how':how,'yahoo':yahoo},open('/tmp/e5b/match.json','w'),indent=0)
sec.to_parquet('/tmp/e5b/sec.parquet')
