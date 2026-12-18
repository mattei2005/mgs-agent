from pathlib import Path
import json,subprocess,os,sys
os.umask(0o077)
b=Path(__file__).resolve().parent; h=Path(json.loads((b/'h_prepare.log').read_text())['run_dir']); ts=json.loads((h/'targets.json').read_text()); scr=b/'h-strips'
for n in map(int,sys.argv[1:]):
 strips=[]
 batch=[json.loads(line) for line in (b/f'h-batch{n}.log').read_text().splitlines() if line.strip()]
 for k in [v['account_id'] for v in batch if 'account_id' in v]:
  r=json.loads((h/(k+'-receipt.json')).read_text()); es=json.loads((h/(k+'-elements.json')).read_text())['elements']; x,y,w,hh=next(e['bounds'] for e in es if e['role']=='DataItem' and e['label']==r['row_label']); pic=r['screenshot']; safe=scr/(k+'.png'); assert 395<=x<=398 and y>=463 and hh>=50
  subprocess.run(['convert',pic,'-crop','850x40+100+37','+repage','-write','mpr:url','+delete',pic,'-crop',f'490x{hh}+{x}+{y}','+repage','-write','mpr:name','+delete',pic,'-crop',f'225x{y+hh-426}+1847+426','+repage','-write','mpr:bal','+delete','mpr:name','mpr:bal','+append','-background','white','-gravity','west','-extent',f'850x{y+hh-426}','-write','mpr:body','+delete','mpr:url','mpr:body','-append','-bordercolor','#cbd5e1','-border','0x4',str(safe)],check=True);strips.append(str(safe))
 subprocess.run(['convert',*strips,'-append',str(scr/f'batch{n}.png')],check=True)
 print(scr/f'batch{n}.png')