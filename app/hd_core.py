import swisseph as swe, sys
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
W=[41,19,13,49,30,55,37,63,22,36,25,17,21,51,42,3,27,24,2,23,8,20,16,35,45,12,15,52,39,53,62,56,31,33,7,4,29,59,40,64,47,6,46,18,48,57,32,50,28,44,1,43,14,34,9,5,26,11,10,58,38,54,61,60]
assert sorted(W)==list(range(1,65))
C={'Голова':[64,61,63],'Аджна':[47,24,4,17,43,11],'Горло':[62,23,56,35,12,45,33,8,31,20,16],'G':[1,13,25,46,2,15,10,7],'Эго':[21,40,26,51],'Сакральный':[34,5,14,29,59,9,3,42,27],'Эмоциональный':[36,22,37,6,49,55,30],'Селезёнка':[48,57,44,50,32,28,18],'Корень':[53,60,52,19,39,41,58,38,54]}
G={g:c for c,l in C.items() for g in l}; assert len(G)==64
CH=[(1,8),(2,14),(3,60),(4,63),(5,15),(6,59),(7,31),(9,52),(10,20),(10,34),(10,57),(11,56),(12,22),(13,33),(16,48),(17,62),(18,58),(19,49),(20,34),(20,57),(21,45),(23,43),(24,61),(25,51),(26,44),(27,50),(28,38),(29,46),(30,41),(32,54),(34,57),(35,36),(37,40),(39,55),(42,53),(47,64)]
assert len(CH)==36
PL=[('Солнце',0),('Земля',None),('Луна',1),('Сев.узел',11),('Юж.узел',None),('Меркурий',2),('Венера',3),('Марс',4),('Юпитер',5),('Сатурн',6),('Уран',7),('Нептун',8),('Плутон',9)]
F=swe.FLG_MOSEPH
def lon(jd,p): return swe.calc_ut(jd,p,F)[0][0]
def gl(x):
    y=(x-302)%360; g=int(y//5.625); return W[g],int((y-g*5.625)//0.9375)+1
def pos(jd):
    r={}
    for n,p in PL:
        if p is not None: r[n]=lon(jd,p)
    r['Земля']=(r['Солнце']+180)%360; r['Юж.узел']=(r['Сев.узел']+180)%360
    return {n:r[n] for n,_ in PL}
def jd(u): return swe.julday(u.year,u.month,u.day,u.hour+u.minute/60+u.second/3600)
def design(j):
    s=(lon(j,0)-88)%360; a=j-95;b=j-84
    for _ in range(80):
        m=(a+b)/2
        if ((lon(m,0)-s+180)%360-180)<0: a=m
        else: b=m
    return m
def chart(u):
    j=jd(u); dj=design(j); P={n:gl(x) for n,x in pos(j).items()}; D={n:gl(x) for n,x in pos(dj).items()}
    act={g for g,_ in P.values()}|{g for g,_ in D.values()}
    ch=[c for c in CH if c[0] in act and c[1] in act]
    adj={c:set() for c in C}
    for a,b in ch: adj[G[a]].add(G[b]); adj[G[b]].add(G[a])
    de={c for c in C if adj[c]}
    seen=set(); comps=[]
    for c in de:
        if c in seen: continue
        st=[c]; k=set()
        while st:
            x=st.pop()
            if x in k: continue
            k.add(x); st+=adj[x]
        seen|=k; comps.append(k)
    thr=next((k for k in comps if 'Горло' in k),set()); mot={'Эго','Сакральный','Эмоциональный','Корень'}
    mt=bool(thr&mot)
    # мотор-горло: связность через каналы
    if not de: t='Рефлектор'
    elif 'Сакральный' in de: t='Манифестирующий генератор' if mt else 'Генератор'
    else: t='Манифестор' if mt else 'Проектор'
    if not de: a='Лунный'
    elif 'Эмоциональный' in de: a='Эмоциональный'
    elif 'Сакральный' in de: a='Сакральный'
    elif 'Селезёнка' in de: a='Селезёночный'
    elif 'Эго' in de: a='Эго'
    elif 'G' in de: a='Самопроецируемый'
    else: a='Ментальный'
    return dict(type=t,auth=a,prof=f"{P['Солнце'][1]}/{D['Солнце'][1]}",defn=len(comps),centers=sorted(de),open=[c for c in C if c not in de],ch=ch,P=P,D=D,cross=(P['Солнце'][0],P['Земля'][0],D['Солнце'][0],D['Земля'][0]),dj=swe.revjul(dj),comps=comps,act=act)
def loc(y,m,d,h,mi,tz): return datetime(y,m,d,h,mi,tzinfo=ZoneInfo(tz)).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)
