import re,sys,pandas as pd
L=open(sys.argv[1]).read().splitlines()
start,end=13890,28490
hdr=re.compile(r'^\s{0,8}(\d{1,3})\s*\(((?:CBS|N|UM|FLP|MLC)\s?[\d\-+ abN]+)')
heads=[];last=0
for i,l in enumerate(L):
    if start<=i<end and (m:=hdr.match(l)):
        nr=int(m.group(1))
        if nr>last: heads.append((i,nr,m.group(2).strip())); last=nr
KINGS=[('Burna-Buriaš II',r'bu[rm][- ·]?na|burna'),('Kurigalzu',r'ku[- ]?r\S{0,2}[- ]?gal[- ]?zu|kurig|ku-ri-'),('Nazi-Maruttaš',r'na[- ]?zi|nazi'),
 ('Kadašman-Turgu',r'ka[- ]?da[sš]?[- ]?man[- ]?tur|turgu'),('Kadašman-Enlil',r'ka[- ]?da[sš]?[- ]?man[- ]?(en|d?en)|man-en'),('Kudur-Enlil',r'ku[- ]?du[r]?[- ]?(en|d?en|ri)|kudur'),
 ('Šagarakti-šuriaš',r'[sš]a[- ]?ga[- ]?rak|sagarak|[sš]agar'),('Kaštiliaš IV',r'ka[sš][- ]?til|kastil'),('Adad-šuma-iddina',r'adad-[sš]uma-iddina'),('Enlil-nadin-šumi',r'enlil-n[aä]din')]
def king(s):
    s=s.lower()
    for k,p in KINGS:
        if re.search(p,s): return k
    return None
mu=re.compile(r'\bMU\]?[\. ]?[\'\[\]r]*([\dIlOo]{1,2}|X|x)?[\'\]]*[\. ]?(?:KAM|KÄM)|\bMU[\. ](\d{1,2})\b|\bMU\.?SAG\.?NAM|(\d{1,2})\.\s*Jahr(?:es)?\s+des|Akzessionsjahr')
rows=[]
for k,(i,nr,mus) in enumerate(heads):
    j=heads[k+1][0] if k+1<len(heads) else min(i+200,end)
    body=[]
    for l in L[i+1:j]:
        if re.match(r'^\s*(Z\.|z\.|\d{4}\s|"?\d{4})',l) or re.match(r'^\s*\d{3,4}\s+[A-Z]',l) and 'KAM' not in l: 
            if re.match(r'^\s*(Z\.|z\.)',l): break
        body.append(l)
    found=[]
    for t,l in enumerate(body):
        for m in mu.finditer(l):
            g=[x for x in m.groups() if x]; yr=(g[0] if g else '0').replace('I','1').replace('l','1').replace('O','0').replace('o','0'); yr=yr if yr.isdigit() else None
            ctx=' '.join(body[t:t+3])
            kg=king(l[m.start():]+' '+' '.join(body[t+1:t+3]))
            found.append((int(yr) if yr else None,kg))
    good=[f for f in found if f[1]]
    rows.append(dict(nr=nr,museum_no=mus,year=good[0][0] if good else (found[0][0] if found else None),king=good[0][1] if good else None,
                     n_found=len(found),kings_found=';'.join(sorted({f[1] for f in good})) ))
D=pd.DataFrame(rows); D.to_csv(sys.argv[2],index=False)
print(len(D),'texts | with king',D.king.notna().sum(),'| conflicting kings',(D.kings_found.str.contains(';')).sum())
print(D.king.value_counts().to_string())
