import json, re, sys, os
from pathlib import Path
from PIL import Image, ImageDraw
os.umask(0o077)
b=Path(__file__).resolve().parent; h=Path(json.loads((b/'prepare.log').read_text())['run_dir'])
for arg in sys.argv[1:]:
 n=int(arg); targets=json.loads((h/'targets.json').read_text())[(n-1)*6:n*6]; panels=[]
 for i,t in enumerate(targets,1):
  aid=t['account_id']; p=h/f'{aid}-receipt.json'
  if not p.exists():continue
  r=json.loads(p.read_text()); im=Image.open(r['screenshot']).convert('RGB'); assert im.size==(2558,1390),im.size
  text=Path(r['text_path']).read_text(); positions=[k for k,l in enumerate(text.splitlines()) if r['row_label'] in l]; assert positions
  # Preserve native URL, header, and first three possible exact search rows. Exclude unrelated profile/UI chrome.
  height=310
  panel=Image.new('RGB',(1100,height),'white'); draw=ImageDraw.Draw(panel); draw.text((8,3),f'PAINEL {i}',fill='black')
  panel.paste(im.crop((125,43,1050,81)),(10,17)); panel.paste(im.crop((398,558,1003,835)),(10,57)); panel.paste(im.crop((1825,558,2235,835)),(620,57)); panels.append(panel)
 if panels:
  out=Image.new('RGB',(1100,len(panels)*310),'white')
  for i,p in enumerate(panels):out.paste(p,(0,310*i))
  dest=b/f'h-mosaic-{n}.png';out.save(dest);print(dest)
