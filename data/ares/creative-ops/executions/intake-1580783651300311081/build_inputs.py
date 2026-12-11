"""Task-local context, QA and registration for Kelly's Dec 10 flat intake."""
import json,hashlib,sys,subprocess,re
from PIL import Image,ImageChops,ImageStat,ImageDraw
from intake_task import P,O,THREAD,CH,HUMAN,COUNT,b,flat,OP
from pathlib import Path

def j(p):return json.loads(p.read_text())
def put(p,v):
 if p.exists():assert j(p)==v
 else:b.atomic_json(p,v)
rows=j(P/'frozen.json'); prep=j(P/'preparation.json'); assert len(rows)==len(prep)==COUNT
ids={x['id'] for x in rows}; assert ids=={x['source_id'] for x in prep}
by={x['source_id']:x for x in prep}
claims=[(2765,2774,'MARSHMALLOW COMFORTER'),(2775,2784,'MYSTERY SQUISHY TOYS'),(2788,2797,'AI SMART GLASSES'),(2798,2807,'CANDLE WARMER LAMPS'),(2808,2817,'C3D PUFFY PAINT KITS'),(2818,2827,'WIRELESS SEAMLESS BRAS'),(2828,2837,'WIRELESS CHARGING SPEAKER STANDS')]
people={2770:'Mão e manga tocam o edredom no detalhe inferior direito.',2775:'Duas mãos apertam brinquedos no topo.',2776:'Duas mãos apertam brinquedos na base.',2778:'Mão aperta pata rosa no canto superior esquerdo.',2782:'Mão aperta brinquedo de gato no canto superior esquerdo.',2784:'Mão aperta brinquedo de gato no canto superior direito.',2795:'Mão em primeiro plano e rosto com óculos ao fundo.',2797:'Rosto de mulher usando óculos ao fundo.'}
items=[]; qa={}; jpegs=[]
for i,x in enumerate(rows,1):
 p=by[x['id']]; n=int(re.match(r'\d+_(\d+)',x['name'])[1]); product,=[t for a,z,t in claims if a<=n<=z]; headline=f'{product} FOR TRIAL'; note='O título mostra literalmente C3D; provável erro de grafia de 3D. Arte preservada sem edição.' if 2808<=n<=2817 else ''
 qa[x['id']]={'claim':headline,'angle':headline.replace(' ','_'),'person':'PV' if n in people else 'NV','person_evidence':people.get(n,'Nenhuma parte humana visível na revisão da peça.'),'language':'EN','qa':True,'content_notes':note}
 raw=Path(p['raw']); clean=Path(p['clean']); data=clean.read_bytes(); assert p['metadata_clean'] is True and p['width']==1080 and p['height']==1920 and p['name']==x['name']
 assert (p['format'],x['mimeType']) in (('JPEG','image/jpeg'),('PNG','image/png'))
 with Image.open(raw) as a,Image.open(clean) as c:
  diff=ImageChops.difference(a.convert('RGB'),c.convert('RGB')); mae=sum(ImageStat.Stat(diff).mean)/3
  if p['format']=='PNG':assert diff.getbbox() is None
  else:jpegs.append((mae,x['name'].split(' US_')[0],raw,clean))
 y={**x,**p,'index':i,'raw_path':str(raw),'clean_path':str(clean),'clean_size':len(data),'clean_md5':hashlib.md5(data).hexdigest(),'raw_clean_mean_abs_pixel_delta':mae};items.append(y)
assert len(qa)==len(items)==70 and len(jpegs)==40 and len({x['clean_sha256'] for x in items})==70
if sys.argv[1]=='review':
 sheet=Image.new('RGB',(1560,980),'#161616');draw=ImageDraw.Draw(sheet)
 for j,(mae,label,raw,clean) in enumerate(sorted(jpegs,reverse=True)[:6]):
  for k,p in enumerate((raw,clean)):
   with Image.open(p) as im:
    im.thumbnail((250,450)); x=(j%3)*520+k*260; y=(j//3)*490;sheet.paste(im.convert('RGB'),(x+5,y+25)); draw.text((x+5,y+5),f"{label} {'RAW' if not k else 'CLEAN'} {mae:.3f}",fill='white')
 sheet.save(P/'jpeg-comparison.jpg',quality=92)
 print('PNG pixel-identical',COUNT-len(jpegs),'JPEG maximum mean delta',round(max(x[0] for x in jpegs),4));sys.exit(0)
# Final independent clean review is saved as an explicit gate before register.
review=j(O/'clean-qa-gate.json');assert review['passed'] is True and review['png_pixel_identical']==COUNT-len(jpegs) and review['jpeg_compared']==6
put(O/'frozen-discovery.json',{'thread_id':THREAD,'source_message_id':THREAD,'source_channel_id':CH,'operation':OP,'destination_mode':'common','preserve_same_id':True,'sources':rows})
put(O/'prepared.json',{'items':items});put(O/'reviews.json',qa)
d=b.Drive(False); fields='nextPageToken,files(id,name,parents,mimeType,size,createdTime,modifiedTime,md5Checksum,sha256Checksum,version,properties,appProperties,capabilities(canDownload,canEdit,canMoveItemWithinDrive))'; pat=r'^\d+_\d+ US_SHEIN_EN_10-12 - .+ - K\. \(INGLES\)\.(jpg|png)$'; live=d.api('GET','files',dict(q=f"'{flat.UPLOAD}' in parents and trashed = false",fields=fields,pageSize=100,supportsAllDrives='true',includeItemsFromAllDrives='true'));assert not live.get('nextPageToken'); now={x['id']:x for x in live['files'] if re.match(pat,x['name']) and x['createdTime'].startswith('2026-12-11T03:0')};assert now=={x['id']:x for x in rows}
args=['--operation',OP,'--manager','Kelly','--destination','common','--requester-id',HUMAN,'--channel-id',CH,'--message-id',THREAD];args += [a for x in sorted(ids) for a in ('--source-id',x)]
action=sys.argv[1];assert action in ('dry','apply')
if action=='apply':
 plan=j(O/'registration-plan.json');assert plan['status']=='verified_plan' and plan['sources']==COUNT
out=subprocess.run([sys.executable,str(b.BASE/'scripts/ares_flat_intake.py'),'register',*args,*(['--apply'] if action=='apply' else [])],check=True,capture_output=True,text=True,timeout=220)
r=json.loads(out.stdout);print(r,flush=True)
if action=='dry':assert r['status']=='verified_plan' and r['sources']==COUNT;put(O/'registration-plan.json',r)
else:
 c=b.read_json(flat.REQUESTS)['requests'][r['request_id']];assert r['request_id']==plan['request_id'] and r['status']=='registered' and {x['id'] for x in c['sources']}==ids and c['requested_by_discord_id']==HUMAN and c['status']=='registered';put(O/'request.json',r)
