import sys
from collections import Counter
sys.path.insert(0,'/root/mgs-agent/scripts')
import ares_archive_bridge as b
from pathlib import Path
p=Path(__file__).parent
prepared=b.read_json(p/'prepared.json')['items']
groups={
 'PORTABLE POWER STATIONS':[1,3,4,5,9,10,13,14],
 'DIY BOOK NOOK KITS':[2,6,7,8,11,12,15,16],
 'MOTION GAMING SYSTEMS':[17,19,22,23,24,26,30,31],
 'PEEL-OFF LIP STAINS':[18,20,21,25,27,28,29,32],
}
evidence20={6,8,11,12,15,32}; evidence50={2,7,16}
notes={
 1:'Painel da estação desfocado em um close.',2:'Texto secundário de abertura parcialmente distorcido; headline dominante legível.',
 7:'Abertura: “ATTENTION, DIY BOOK / NOOIK KIT FANS!” (NOOIK); a faixa principal escreve NOOK.',
 10:'Visor exibe 8% e 90% sem contexto evidente.',12:'Quadro final desfocado; headline continua legível.',13:'Quadro de 20% com imagem fortemente desfocada.',
 17:'Legendas secundárias a partir de 50% corrompidas; encerramento ininteligível em parte.',
 19:'Marca-d’água TikTok no canto superior esquerdo, @ não confirmado; legenda secundária final ininteligível.',
 23:'Abertura desfocada e legenda secundária de encerramento corrompida.',
 24:'Texto de abertura “ATTENTIONN, FANS OF MOTION GAMING SYSTEM!”; N extra em ATTENTIONN e SYSTEM singular.',
 25:'Quadro final mostra estojo preto, não um tubo de tintura labial; headline continua anunciando lip stains.',
 26:'Legendas secundárias de 50% e encerramento com texto corrompido (ex.: “Don’t mise out !”).',
 28:'Marca-d’água TikTok no canto inferior direito aos 50%; @ não confirmado.',
 30:'Legenda intermediária: “ANSWER ONE QUESTION AND EXTINE YOUR FEES”.',
 31:'Legendas secundárias com repetições (“for for”, “receive receive”) e encerramento malformado.',
}
byidx={i:g for g,ids in groups.items() for i in ids};assert sorted(byidx)==list(range(1,33))
rows={}
for x in prepared:
 i=x['index'];group=byidx[i]
 assert x['name'].split(' - ')[1].replace('  ',' ')==group and x['height']>x['width'] and x['frames_equal'] is True and x['audio_equal'] is True and x['metadata_clean'] is True
 at=x['duration']*(.2 if i in evidence20 else .5) if i in evidence20|evidence50 else .05
 rows[x['id']]={'qa':True,'person':'PV','language':'EN','angle':('FREE '+group.replace('-',' ')).replace(' ','_'),'claim':'FREE '+group,'content_notes':notes.get(i,''),'person_evidence_seconds':round(at,3),'person_evidence_frame':x['frames'][1 if i in evidence20 else 2 if i in evidence50 else 0],'placement':'vertical 9:16','watermark':'TikTok' if i in {19,28} else None}
assert len(rows)==32
b.atomic_json(p/'reviews.json',rows)
print({'reviewed':len(rows),'groups':dict(Counter(x['angle'] for x in rows.values())),'watermarks':sum(bool(x['watermark']) for x in rows.values())})
