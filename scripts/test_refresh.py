import json, tempfile, shutil, unittest
from pathlib import Path
from refresh import run, read_data
ROOT=Path(__file__).resolve().parents[1]
class RefreshTests(unittest.TestCase):
 def test_collection_limits(self):
  from refresh import in_collection, merge
  limits=json.loads((ROOT/'config.json').read_text())['collection']
  source={'country':'Sweden'}
  row={'type':'sailboat','model':'Test 45','country':'Sweden','url':'https://example.com/boat/wide','year':1980,'loa':13.7,'price':120000,'currency':'EUR'}
  data={'ads':[],'config':{'collection':limits}}
  self.assertTrue(in_collection(row,limits))
  self.assertFalse(in_collection({**row,'price':151000},limits))
  self.assertFalse(in_collection({**row,'loa':16},limits))
  self.assertTrue(in_collection({},limits))
  merge(data,[row,{**row,'url':'https://example.com/boat/out','price':200000}],source,'2026-12-07T16:00:00Z')
  self.assertEqual(len(data['ads']),1)
  merge(data,[{**row,'price':160000,'status':'Sold'}],source,'2026-12-07T17:00:00Z')
  self.assertEqual(len(data['ads']),1)
  self.assertEqual(data['ads'][0]['availability'],'history');self.assertEqual(data['ads'][0]['soldDate'],'2026-12-07T16:00:00Z')
  self.assertEqual(len(data['ads'][0]['priceHistory']),2)
 def test_new_price_history_duplicates_and_email(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t)
   for f in ('data.js','sources.json','alerts.json','config.json'):shutil.copy(ROOT/f,root/f)
   source={'name':'Test fixture only','country':'Sweden','url':'https://example.com/','mode':'json','feedUrl':'https://example.com/boats.json','authorized':True}
   (root/'sources.json').write_text(json.dumps([source]));a=json.loads((root/'alerts.json').read_text());a['enabled']=True;(root/'alerts.json').write_text(json.dumps(a))
   row={'type':'sailboat','model':'Test 37','country':'Sweden','url':'https://example.com/boat/1','year':2000,'loa':11.4,'price':50000,'currency':'EUR','physicalBoatId':'fixture-1','vatStatus':'Paid (reported)','engineYear':2019,'photo':'https://example.com/photo.jpg'}
   row2={**row,'url':'https://example.com/boat/2','physicalBoatId':'fixture-2'}; emails=[]
   d=run(root,lambda _: [row,row2],lambda boats: emails.append([b['id'] for b in boats]),'2026-12-07T16:00:00Z');self.assertEqual(len(d['ads']),21);self.assertEqual(len(emails[0]),2)
   changed={**row,'price':48000,'url':'https://example.com/other/1'}
   d=run(root,lambda _: [changed,row2],lambda boats:emails.append(boats),'2026-12-07T17:00:00Z');self.assertEqual(len(d['ads']),21);self.assertEqual(len(emails),1);boat=next(b for b in d['ads'] if b.get('physicalBoatId')=='fixture-1');self.assertEqual([x['price'] for x in boat['priceHistory']],[50000,48000]);self.assertEqual(boat['alternateUrls'],[row['url']]);self.assertEqual(boat['engineYear'],2019)
   def fail(_):raise RuntimeError('test outage')
   d=run(root,fail,now='2026-12-07T18:00:00Z');self.assertEqual(len(d['ads']),21);self.assertIn('failed',d['refresh']['sources'][0]['message'])
 def test_complete_source_removal_and_return(self):
  from refresh import merge
  source={'country':'Finland','url':'https://example.com/'}
  row={'type':'sailboat','model':'Test 37','country':'Finland','url':'https://example.com/boats/1','year':2000,'loa':11.4,'price':50000,'currency':'EUR'}
  d={'ads':[]};a='2026-12-07T10:00:00Z';b='2026-12-07T11:00:00Z';c='2026-12-07T12:00:00Z'
  merge(d,[row],source,a,complete=True);boat=d['ads'][0];self.assertEqual(boat['availability'],'available')
  merge(d,[],source,b,complete=False);self.assertEqual(boat['availability'],'available')
  merge(d,[],source,b,complete=True);self.assertEqual(boat['availability'],'history');self.assertEqual(boat['soldDate'],a)
  merge(d,[row],source,c,complete=True);self.assertEqual(boat['availability'],'available');self.assertNotIn('soldDate',boat)
if __name__=='__main__':unittest.main()
