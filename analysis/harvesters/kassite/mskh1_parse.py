"""Parse Brinkman, MSKH I (1976), catalogue section .2 (economic texts): king (section letter), regnal year, museum number."""
import re,sys,pandas as pd
T=open(sys.argv[1]).read()
T=re.sub(r'(?<=\b[a-zA-Z]) (?=[a-zA-Z]\b)','',T)  # undo letter-spaced OCR ("a c e" -> "ace")
L=T.splitlines()
K=dict(A='Abi-Rattaš',B='Adad-šuma-iddina',C='Adad-šuma-uṣur',D='Agum',E='Burna-Buriaš',F='Enlil-nadin-ahi',G='Enlil-nadin-šumi',H='Gandaš',I='Harba-x',
 J='Kadašman-Enlil',K='Kadašman-Harbe',L='Kadašman-Turgu',M='Kara-hardaš',N='Karaindaš',O='Kaštiliaš',P='Kudur-Enlil',Q='Kurigalzu',R='Marduk-apla-iddina I',
 S='Meli-Šipak',T='Nazi-Bugaš',U='Nazi-Maruttaš',V='Šagarakti-šuriaš',W='Tukulti-Ninurta',X='Ulam-Buriaš',Y='Urzigurumaš',Z='Zababa-šuma-iddina')
code=re.compile(r"^\s{0,40}'?([A-Z0])\s?[.,]\s?2\s?[.,]\s?(\d{1,3})\s?[.,]\s?(\d{1,3})\b")
mus=re.compile(r"\*?\b(CBS|UM|Ni\.|N|HS|BM|FLP|MLC|YBC|NBC|IM|A|VAT)\s?\.?\s?(\d{1,2}-\d{1,2}-\d{1,4}|\d{1,6}[a-z]?)")
yr=re.compile(r"\byear\s*(\d{1,2})|\b(ace|acc)\s?\.?\s*year|MU\.?\s*SA\.?\s*NAM|MU\.Gs\.SA")
rows=[];cur=None
for i,l in enumerate(L+['']):
    m=code.match(l)
    if m or i==len(L):
        if cur: rows.append(cur)
        cur=None
        if m:
            let=m.group(1).replace('0','O'); cur=dict(code=f'{let}.2.{m.group(2)}.{m.group(3)}',king=K.get(let),text=l[m.end():],line=i)
    elif cur and len(cur['text'])<600 and l.strip():
        cur['text']+=' '+l.strip()
out=[]
for r in rows:
    t=r['text']; y=yr.search(t)
    year=(int(y.group(1)) if y.group(1) else 0) if y else None
    ms=[(a,b) for a,b in mus.findall(t)]
    first=None
    for a,b in ms:
        if a in('CBS','UM','N','Ni.','FLP','HS','MLC'): first=f"{a.rstrip('.')} {b}"; break
    out.append(dict(code=r['code'],king=r['king'],year=year,museum_no=first,all_numbers='; '.join(f'{a} {b}' for a,b in ms),cast=('cast' in t),raw=t[:250]))
D=pd.DataFrame(out); D.to_csv(sys.argv[2],index=False)
print(len(D),'entries | with year',D.year.notna().sum(),'| with museum no',D.museum_no.notna().sum())
print(D.groupby('king').agg(n=('code','size'),yr=('year','count'),mus=('museum_no','count')).sort_values('n',ascending=False).head(15))
