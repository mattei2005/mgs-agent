import importlib.util,json,copy,hashlib
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).parent;s=importlib.util.spec_from_file_location('a',R/'intraday.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
original=a.d.load;review=original(R/'approved-review.json');fixtures=[]
def case(name,change=None):
 def load(p):
  if Path(p)==R/'approved-review.json':
   v=copy.deepcopy(review)
   if change:change(v)
   return v
  return original(p)
 with patch.object(a.d,'load',load):
  try:a.validate_review();accepted=True
  except (AssertionError,FileNotFoundError):accepted=False
 assert accepted==(change is None),name
 fixtures.append({'fixture':name,'passed':True})
case('valid_current_review')
case('wrong_request_rejected',lambda v:v.update(request_id='different'))
case('missing_binding_rejected',lambda v:v.update(bindings=[]))
case('changed_artifact_hash_rejected',lambda v:v['sha256'].update({next(iter(v['sha256'])):'0'*64}))
case('missing_artifact_rejected',lambda v:v['sha256'].pop(next(iter(v['sha256']))))
out={'request_id':a.MID,'status':'PASS','tests_run':len(fixtures),'fixtures':fixtures,'review_sha256':hashlib.sha256((R/'approved-review.json').read_bytes()).hexdigest()};a.d.save(R/'gate-test-results.json',out);print(json.dumps(out))
