#!/usr/bin/env python3
"""İstasyon dosyalarındaki il ve ilçe adlarını resmi il/ilçe listesine göre düzeltir, boş il/ilçeleri en yakın istasyondan tamamlar, aynı şarj ağının aynı noktadaki tekrar kayıtlarını teke indirir ve yakıt/şarj dosyalarını ayrı yazar.
Kullanım: python3 temizle_ilce.py giris.json ilce.json il.json istasyonlar_yakit.json istasyonlar_sarj.json
(ilce.json / il.json: github.com/cosmohacker/turkiye-iller-ve-ilceler-json)"""
import json,sys,collections,re,math
def fold(s):
    s=str(s or '').replace('İ','i').replace('I','i').replace('ı','i').lower()
    s=s.translate(str.maketrans('çğöşü','cgosu'))
    return re.sub(r'[^a-z0-9]+',' ',s).strip()
def km(a,b,c,d):
    r=math.pi/180;dl=(c-a)*r;dg=(d-b)*r
    h=math.sin(dl/2)**2+math.cos(a*r)*math.cos(c*r)*math.sin(dg/2)**2
    return 12742*math.asin(math.sqrt(h))
def phpmyadmin(p):
    for o in json.load(open(p,encoding='utf-8')):
        if o.get('type')=='table': return o['data']
src,ilcep,ilp,out_yakit,out_sarj=sys.argv[1:6]
TAKMA={'eyup':'eyupsultan','dogubeyazit':'dogubayazit','s karahisar':'sebinkarahisar','m kemalpasa':'mustafakemalpasa','s kochisar':'sereflikochisar','konyaeregli':'eregli','ondokuzmayis':'ondokuz mayis','mayis':'ondokuz mayis'}
iller={x['id']:x['name'] for x in phpmyadmin(ilp)}
il_resmi={fold(v):v for v in iller.values()}
sozluk=collections.defaultdict(dict)
for x in phpmyadmin(ilcep): sozluk[fold(iller[x['il_id']])][fold(x['name'])]=x['name']
d=json.load(open(src,encoding='utf-8'))
sayac=collections.Counter();bulunamayan=collections.Counter()
for x in d:
    x['n']=re.sub(r'^XXX+\s*-\s*','',str(x.get('n') or ''),flags=re.I).strip()
    ilf=fold(x.get('il') or '')
    if ilf in il_resmi: x['il']=il_resmi[ilf]
    ham=x.get('ic') or '';sz=sozluk.get(ilf,{})
    k=fold(re.sub(r'\(.*?\)','',ham))
    if not k: x['ic']='';sayac['bos']+=1;continue
    k=TAKMA.get(k,k)
    if k==ilf: x['ic']='MERKEZ';sayac['merkez']+=1;continue
    t=k.split()
    if ilf and len(t)>1 and ' '.join(t[-len(ilf.split()):])==ilf: t=t[:-len(ilf.split())]
    if ilf and len(t)>1 and ' '.join(t[:len(ilf.split())])==ilf: t=t[len(ilf.split()):]
    bulundu=None
    for n in range(len(t),0,-1):
        for i in range(len(t)-n+1):
            g=' '.join(t[i:i+n])
            if g in sz: bulundu=sz[g];break
        if bulundu:break
    if not bulundu and 'merkez' in t: bulundu='MERKEZ'
    if bulundu: x['ic']=bulundu;sayac['eslesti']+=1
    else: x['ic']='';sayac['bulunamadi']+=1;bulunamayan[(x.get('il',''),ham)]+=1
gor=set();yeni=[]
for x in d:
    if x.get('tur')=='sarj':
        k=(x['m'],round(x['e'],4),round(x['b'],4))
        if k in gor: sayac['tekrar_silindi']+=1;continue
        gor.add(k)
    yeni.append(x)
d=yeni
kutu={}
for x in d:
    if x.get('tur')=='yakit' and x.get('il'):
        b=kutu.setdefault(x['il'],[99,99,0,0]);b[0]=min(b[0],x['e']);b[1]=min(b[1],x['b']);b[2]=max(b[2],x['e']);b[3]=max(b[3],x['b'])
ilsay=collections.defaultdict(set)
for x in d:
    if x.get('tur')=='sarj': ilsay[(round(x['e'],5),round(x['b'],5))].add(x.get('il',''))
M=0.4;yeni=[]
for x in d:
    if x.get('tur')=='sarj':
        b=kutu.get(x.get('il',''))
        if len(ilsay[(round(x['e'],5),round(x['b'],5))])>=3 or (b and not(b[0]-M<=x['e']<=b[2]+M and b[1]-M<=x['b']<=b[3]+M)):
            sayac['supheli_koordinat_silindi']+=1;continue
    yeni.append(x)
d=yeni
# Boş il/ilçeleri en yakın bilinen istasyondan tamamla
bilinen=[x for x in d if x.get('il') and x.get('ic')]
il_bilinen=collections.defaultdict(list)
for x in bilinen: il_bilinen[x['il']].append(x)
for x in d:
    if not x.get('il'):
        en_yakin=min(bilinen,key=lambda k:km(x['e'],x['b'],k['e'],k['b']))
        x['il']=en_yakin['il'];x['ic']=en_yakin['ic'];sayac['il_tamamlandi']+=1
    elif not x.get('ic'):
        aday=il_bilinen.get(x['il']) or bilinen
        x['ic']=min(aday,key=lambda k:km(x['e'],x['b'],k['e'],k['b']))['ic'];sayac['ic_tamamlandi']+=1
yakit=[x for x in d if x.get('tur')=='yakit']
sarj=[x for x in d if x.get('tur')=='sarj']
json.dump(yakit,open(out_yakit,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
json.dump(sarj,open(out_sarj,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print(dict(sayac));print('eşleşmeyenler (ilk 40):',bulunamayan.most_common(40))
