import concurrent.futures as cf, datetime as dt, gzip, json, re, subprocess, unicodedata, urllib.request, xml.etree.ElementTree as ET
from urllib.parse import urlparse
from pathlib import Path
now=dt.datetime.now(dt.timezone.utc)
def norm(s):
 s=''.join(c for c in unicodedata.normalize('NFKD',s.casefold().replace('ı','i')) if not unicodedata.combining(c))
 s=re.sub(r'\([^)]*\)|\[[^]]*\]','',s)
 return re.sub(r'[^a-z0-9]','',re.sub(r'\b(?:hd|fhd|uhd|sd|1080p|720p)\b','',s))
aliases={'tv100':'tv100','cnnturk':'cnnturk','showtv':'showtv','nowtv':'now','fox':'now','360tv':'360','tv360':'360','tv2':'teve2','a2tv':'a2','fbtv':'fenerbahcetv','haberturktv':'haberturk','haberturktvtr':'haberturk','trtspor2':'trtsporyildiz','trtspor1':'trtspor','trtsporstar':'trtsporyildiz','htspor':'htspor','trtdiyanetcocuk':'trtdiyanetcocuk','diyanetcocuk':'trtdiyanetcocuk','tv8bucuk':'tv85','flashhabertv':'flashhaber','tele1tv':'tele1','ekoturktv':'ekoturk','tytturk':'tytturk','powerturktv':'powerturk','kralpop':'kralpoptv','showmaxtr':'showmax','turkhabertv':'thturkhaber','trtdiyanet':'diyanettv','ulusal tv':'ulusalkanal'}
def key(s):
 s=norm(re.sub(r'^TR\s*:\s*','',s,flags=re.I))
 return aliases.get(s,s)
def attr(s,k):
 m=re.search(r'\b'+k+r'="([^"]*)"',s)
 return m.group(1) if m else ''
def parse(s):
 info=None
 for line in s.splitlines():
  line=line.strip()
  if line.startswith('#EXTINF:'): info=line
  elif info and line.startswith(('http://','https://')):
   yield info,line
   info=None
def name(info): return info.rsplit(',',1)[-1].strip()
def fetch(u,cap=30_000_000):
 with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'SADIKABI-EPG/1.0'}),timeout=25) as f:
  data=f.read(cap+1)
 if len(data)>cap: raise ValueError('source too large')
 return gzip.decompress(data) if data[:2]==b'\x1f\x8b' else data
def stamp(s):
 try:return dt.datetime.strptime(s[:20],'%Y%m%d%H%M%S %z')
 except:
  try:return dt.datetime.strptime(s[:14],'%Y%m%d%H%M%S').replace(tzinfo=dt.timezone.utc)
  except:return None
# Prioritized candidates: TIAK reported broadcasters, then Turkish online popularity and other national/regional channels. Not an official top-100 ranking.
ranked='TV 100|Kanal D|CNN Türk|Show TV|TRT 1|Star TV|ATV|TRT Spor|TRT Haber|Halk TV|A Spor|Sözcü TV|Beyaz TV|TV8|NTV|Habertürk|NOW|A Haber|Kanal 7|Haber Global|360|HT Spor|TRT Belgesel|DMAX|TLC|beIN Sports Haber|Fenerbahçe TV|TGRT Haber|TV8.5|Cartoon Network|TRT Çocuk|Sports TV|TRT Spor Yıldız|Tivibu Spor|Cine 1|Bloomberg HT|TV4|Tivi 6|teve2|A2|TGRT Belgesel|Yaban TV|24 TV|Ülke TV|TRT Müzik|GZT TV|TBMM TV|TJK TV|TRT 2|Kanal V|KRT TV|Show Max|Akit TV|Minika Çocuk|Ilke TV|Bi Kanal|TYT Türk|Meltem TV|Flash Haber|Minika Go|Ulusal Kanal|Tele 1|Cem TV|TV 41|TVNET|Ekotürk|TRT Diyanet Çocuk|TRT Türk|Bengü Türk TV|Power Türk|Kanal 26|Can TV|Tay TV|Tempo TV|Kanal 58|Kanal 7 Avrupa|Kon TV|Lalegül TV|Haber 61|Spacetoon|A Para|TRT Avaz|Yol TV|Çiftçi TV|Diyanet TV|Köy TV|TV 5|ES TV|Semerkand TV|Zarok TV|Dost TV|Tarım TV|TRT Kürdi|Kanal 38|Ekol TV|İçel TV|CNBC-e|Show Türk|TRT World|Dream Türk|Kral Pop TV'.split('|')
old=list(parse(Path('SADIKABI_V7.m3u').read_text()))
oldkeys={key(name(i)) for i,u in old}
# 100 unique candidates; preserve existing special channel separately.
ranked=list(dict.fromkeys(ranked))[:100]
Path('SADIKABI_V8_CANDIDATES.json').write_text(json.dumps({'method':'Popularity-oriented, not official national ranking','sources':['https://tiak.com.tr/hakkimizda','https://www.canlitv.diy/rating/?tur=tv'],'candidates':ranked},ensure_ascii=False,indent=2))
guideurls=['https://epg.tvcdn.net/guide/tr-guide.xml','https://www.open-epg.com/files/turkey3.xml','https://raw.githubusercontent.com/ahmethascelik/epghost/main/xmltv.xml','https://raw.githubusercontent.com/tecotv2025/Epg/main/tr-guide.xml','https://streams.uzunmuhalefet.com/epg/tr.xml']
guides={}; sources={}
for u in guideurls:
 try:
  root=ET.fromstring(fetch(u)); byid={}
  for p in root.findall('programme'):
   start,stop=stamp(p.get('start','')),stamp(p.get('stop',''))
   if start and stop and stop>now and start<now+dt.timedelta(days=2) and p.findtext('title'):
    byid.setdefault(p.get('channel'),[]).append(p)
  count=0
  for c in root.findall('channel'):
   ps=byid.get(c.get('id'),[])
   if not any(stamp(p.get('start'))<=now<stamp(p.get('stop')) for p in ps):continue
   names=[key(n.text or '') for n in c.findall('display-name')]
   names.append(key(c.get('id','').removesuffix('.tr')))
   for n in names:
    if n and (n not in guides or len(ps)>len(guides[n][1])):guides[n]=(c,ps,u)
   count+=1
  sources[u]=count
 except Exception as e:sources[u]=str(e)
print('EPG sources:',sources,flush=True)
catalog=[]
for u in ['https://iptv-org.github.io/iptv/countries/tr.m3u','https://raw.githubusercontent.com/iptv-org/iptv/master/streams/tr.m3u']:
 try:catalog.extend(parse(fetch(u).decode('utf-8-sig')))
 except Exception as e:print(u,str(e),flush=True)
# Prior audited alternatives for 11 unresolved channels.
prior=json.loads(Path('SADIKABI_V7_REPORT.json').read_text())['results']
previous={key(x['name']):x for x in prior}
# Public catalog, no proxy domains, no paid/restricted sources, no tokens/headers added to bypass blocks.
blocked=('siteyaptim.live','tecostream.xyz','blutv.com','githubusercontent.com')
def acceptable(u):
 h=(urlparse(u).hostname or '').lower()
 return h and not any(h==b or h.endswith('.'+b) for b in blocked) and not re.search(r'/get\.php|/live/[^/]+/[^/]+/\d+',u)
def check(u):
 cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','info','-threads','1','-rw_timeout','12000000','-i',u,'-t','20','-map','0:v:0','-map','0:a:0','-vf','showinfo','-af','ashowinfo','-threads','1','-f','null','-']
 try:
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=55)
  v=[];a=[];res=set()
  for l in p.stderr.splitlines():
   m=re.search(r'pts_time:([+-]?\d+(?:\.\d+)?)',l)
   if not m:continue
   if 'Parsed_ashowinfo' in l:a.append(float(m.group(1)))
   elif 'Parsed_showinfo' in l:
    v.append(float(m.group(1)))
    m2=re.search(r'\bs:(\d+x\d+)',l)
    if m2:res.add(m2.group(1))
  vd=max(v)-min(v) if v else 0;ad=max(a)-min(a) if a else 0
  fatal=bool(re.search(r'error while decoding|invalid data found|corrupt decoded frame|error opening|conversion failed|server returned|decode_slice_header error',p.stderr,re.I))
  return {'url':u,'ok':p.returncode==0 and vd>=19 and ad>=19 and len(v)>=180 and not fatal,'video':round(vd,2),'audio':round(ad,2),'resolution':sorted(res),'frames':len(v)}
 except Exception as e:return {'url':u,'ok':False,'error':str(e)}
def audit(n):
 k=key(n)
 if k in oldkeys:return {'name':n,'key':k,'status':'V7_PASS','epg':k in guides,'attempts':[]}
 opts=[]
 def add(u):
  if acceptable(u) and u not in opts:opts.append(u)
 for info,u in catalog:
  if key(name(info))==k or key(attr(info,'tvg-id').split('@')[0].removesuffix('.tr'))==k:add(u)
 if k in previous:
  add(previous[k]['original'])
  for a in previous[k]['attempts']:add(a['url'])
 result={'name':n,'key':k,'epg':k in guides,'status':'NO_PUBLIC_SOURCE','attempts':[]}
 # Paid sports / subscription channels not eligible.
 if k in {'tivibuspor','cartoonnetwork'}:
  result['status']='NOT_ADDED_ACCESS_UNCONFIRMED';return result
 for u in opts[:4]:
  a=check(u);result['attempts'].append(a);result['status']='FAILED'
  if a['ok']:
   result.update(status='PASS_EPG' if k in guides else 'PASS_NO_EPG',chosen=u);break
 print(n,result['status'],flush=True)
 return result
with cf.ThreadPoolExecutor(max_workers=12) as pool:results=list(pool.map(audit,ranked))
root=ET.Element('tv',{'generator-info-name':'SADIKABI matched XMLTV'})
output=[]; mapped=[]; added=[]; noepg=[]
def entry(info,u,k):
 if k in guides:
  c,ps,source=guides[k]
  id='sadik.'+k
  ch=ET.SubElement(root,'channel',{'id':id})
  ET.SubElement(ch,'display-name').text=name(info)
  for p in ps:
   p=ET.fromstring(ET.tostring(p));p.set('channel',id);root.append(p)
  if 'tvg-id="' in info:info=re.sub(r'tvg-id="[^"]*"',f'tvg-id="{id}"',info)
  else:info=info.replace('#EXTINF:-1 ',f'#EXTINF:-1 tvg-id="{id}" ')
  mapped.append(name(info))
 return info,u
for info,u in old:output.append(entry(info,u,key(name(info))))
for r in results:
 if r['status'] not in ('PASS_EPG','PASS_NO_EPG'):continue
 n=r['name'];info=f'#EXTINF:-1 tvg-id="sadik.{r["key"]}" tvg-name="{n}" group-title="07 Yeni Kanallar",{n}'
 if r['epg']:output.append(entry(info,r['chosen'],r['key']));added.append(n)
 else:noepg.append((info,r['chosen']))
# XMLTV expects channels before programmes.
root[:]=root.findall('channel')+root.findall('programme')
epgurl='https://raw.githubusercontent.com/gkggl3616-jpg/gplacemanyak/main/SADIKABI_V8_EPG.xml'
def write(path,entries):
 Path(path).write_text('#EXTM3U x-tvg-url="'+epgurl+'" url-tvg="'+epgurl+'"\n"+''.join(i+'\n'+u+'\n' for i,u in entries),encoding='utf-8')
write('SADIKABI_V8.m3u',output)
write('SADIKABI_V8_NO_EPG.m3u',noepg)
ET.ElementTree(root).write('SADIKABI_V8_EPG.xml',encoding='utf-8',xml_declaration=True)
report={'utc':now.isoformat(),'candidates':len(ranked),'retained':len(old),'new_with_epg':len(added),'new_without_epg':len(noepg),'total':len(output),'epg_matched':len(mapped),'epg_sources':sources,'added':added,'mapped':mapped,'results':results}
Path('SADIKABI_V8_REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print({k:v for k,v in report.items() if k!='results'},flush=True)
