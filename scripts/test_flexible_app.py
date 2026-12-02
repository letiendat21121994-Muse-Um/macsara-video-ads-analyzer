"""Observable file/state regression checks. Run directly; no third-party packages."""
import copy, importlib.util, json, tempfile, threading, unittest, urllib.request, urllib.error, io, zipfile
from pathlib import Path
spec=importlib.util.spec_from_file_location('flex',Path(__file__).with_name('flexible_app.py'))
flex=importlib.util.module_from_spec(spec);spec.loader.exec_module(flex)

class AppTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.root=self.base/'creative';self.root.mkdir()
  for i in range(4):(self.root/f'v{i}.mp4').write_bytes(bytes([i])*100)
  excluded=self.root/'Đã lên Ads';excluded.mkdir();(excluded/'do-not-read.mp4').write_bytes(b'excluded')
  self.library=self.base/'learning.sqlite';self.p=flex.Project(self.root,self.library)
  rows=[]
  for v in self.p.data['videos']:
   rows.append({'id':v['id'],'sha256':v['sha256'],'seasonal':False,'analysis':{'summary':'Test footage'},'product':{'status':'verified','title':'Macsara Genius Weft — TEST FIXTURE','type':'Genius Weft','color':'Test Brown','length':'22 inch','url':'https://shop.macsarahair.com/products/test-fixture','collection_url':'https://shop.macsarahair.com/collections/test-fixture','verified_at':flex.now(),'match_note':'Test fixture only, not a real catalog assertion','features':['Fixture feature'], 'price':None}})
  self.p.import_analysis({'videos':rows});self.ids=[v['id'] for v in self.p.data['videos']]
 def tearDown(self):self.tmp.cleanup()
 def create(self):return self.p.create(self.ids[:3],'ring1')
 def test_pruning_and_three_slots(self):
  self.assertEqual(len(self.ids),4)
  with self.assertRaises(ValueError):self.p.create(self.ids[:2],'ring1')
  g=self.create();self.assertEqual(len(g['copies']),2)
  self.assertTrue(all(self.p.path(self.p.video(x)['path']).parent.name==g['id'][:12] for x in g['video_ids']))
  self.assertFalse((self.root/'v0.mp4').exists())
  with self.assertRaises(ValueError):self.p.create(self.ids[1:4],'ring1')
 def test_ring_changes_and_testimonial_gate(self):
  g=self.create();old=copy.deepcopy(g['copies']);self.p.update(g['id'],{'ring_id':'ring2'})
  self.assertNotEqual(old[0]['primary'],g['copies'][0]['primary']);self.assertEqual(len(g['history']),1)
  self.p.update(g['id'],{'ring_id':'ring3'});self.assertEqual(g['copies'],[]);self.assertIn('testimonial',g['generation_status'])
  self.p.video(g['video_ids'][0])['analysis']['testimonial']={'verified':True,'quote':'A real fixture quote.','attribution':'Fixture speaker','source':'fixture-video','timestamp':'00:02'}
  self.p.generate(g);self.assertEqual(len(g['copies']),2);self.assertIn('Fixture speaker',g['copies'][0]['primary'])
 def test_draft_preview_with_unknown_product_details(self):
  for v in self.p.data['videos'][:3]:
   v['product'].update(status='needs_review',title='Candidate SKU — not verified',color=None,length=None,price=None,features=['Unverified claim must not be copied'])
  g=self.create();self.assertEqual(len(g['copies']),2);self.assertEqual(g['match_status'],'pending_confirmation')
  for c in g['copies']:
   self.assertNotIn('Candidate SKU',c['primary']);self.assertNotIn('Unverified claim',c['primary'])
  self.p.update(g['id'],{'ring_id':'ring2'});self.assertEqual(len(g['copies']),2)
 def test_external_removal_dissolves_and_restores_without_overwrite(self):
  g=self.create();moved=self.p.path(self.p.video(g['video_ids'][0])['path']);moved.rename(moved.with_suffix('.removed'))
  (self.root/'v1.mp4').write_bytes(b'user-created-file')
  self.p.scan();self.assertEqual(len(self.p.data['groups']),0);self.assertEqual((self.root/'v1.mp4').read_bytes(),b'user-created-file')
  self.assertTrue(list(self.root.glob('v1-returned-*.mp4')));self.assertEqual(self.p.data['events'][-1]['type'],'dissolved')
 def test_save_reopen_status_reviews_and_independent_learning(self):
  g=self.create();c=g['copies'][0]
  self.p.review(g['id'],c['id'],{'text_stars':1,'headline_stars':5,'metrics':{'ctr':0,'spend':0},'scope':'group'})
  self.p.update(g['id'],{'status':'live','published_on':'2026-12-01','campaign':'Campaign test','adset':'Adset test'})
  self.p.generate(g);self.p.save()
  self.assertNotEqual(g['copies'][0]['template'],c['template']);self.assertEqual(g['copies'][0]['headline_template'],c['headline_template'])
  p2=flex.Project(self.root,self.library);self.assertEqual(p2.data['groups'][0]['status'],'live')
  self.assertEqual(p2.data['reviews'][0]['primary'],c['primary']);self.assertEqual(p2.data['reviews'][0]['metrics']['ctr'],0)
  self.assertEqual(p2.data['reviews'][0]['metrics']['roas'],None)
  self.assertTrue(p2.learning('Genius Weft','ring1'))
 def test_metrics_and_duplicate_votes(self):
  g=self.create();c=g['copies'][0]
  for values in [{'text_stars':6},{'metrics':{'spend':-1}},{'metrics':{'ctr':101}},{'metrics':{'roas':float('nan')}}]:
   with self.assertRaises(ValueError):self.p.review(g['id'],c['id'],values)
  self.p.review(g['id'],c['id'],{'verdict':'Good'});self.p.review(g['id'],c['id'],{'verdict':'Winner'})
  self.assertEqual(len(self.p.data['reviews']),1)
  self.assertEqual(self.p.learning('Genius Weft','ring1')[c['template']]['reviews'],1)
 def test_price_and_hash_validation(self):
  v=self.p.data['videos'][0];r={'id':v['id'],'sha256':v['sha256'],'product':copy.deepcopy(v['product'])}
  r['product'].update(price=12.5,currency='USD',price_kind='exact')
  with self.assertRaises(ValueError):self.p.import_analysis({'videos':[r]})
  r['product']['variant_id']='fixture-variant';self.p.import_analysis({'videos':[r]});self.assertEqual(v['product']['price'],12.5)
  r['sha256']='bad'
  with self.assertRaises(ValueError):self.p.import_analysis({'videos':[r]})
 def test_import_preserves_live_copy(self):
  g=self.create();self.p.update(g['id'],{'status':'live','published_on':'2026-12-01','campaign':'Campaign','adset':'Adset'})
  old=copy.deepcopy(g['copies']);history=copy.deepcopy(g['history']);v=self.p.video(g['video_ids'][0])
  row={'id':v['id'],'sha256':v['sha256'],'analysis':copy.deepcopy(v['analysis']),'product':copy.deepcopy(v['product']),'seasonal':v['seasonal']}
  self.p.import_analysis({'videos':[row]});self.assertEqual(g['copies'],old);self.assertEqual(g['history'],history)
  row['analysis']['summary']='New analysis'
  self.p.import_analysis({'videos':[row]});self.assertEqual(g['copies'],old);self.assertIn('Analysis updated',g['generation_status'])
 def test_move_rollback(self):
  original=self.p.data['videos'][0]['path'];target='Flexible Ads/test/file.mp4'
  self.p.move([{'source':original,'target':target}]);self.assertTrue((self.root/target).is_file())
  self.p.recover();self.assertTrue((self.root/original).is_file());self.assertFalse((self.root/target).exists())
 def test_other_process_revision_is_preserved(self):
  other=flex.Project(self.root,self.library);other.data['events'].append({'type':'external-save'});other.save()
  with self.assertRaises(ValueError):self.p.save()
  self.p.refresh();self.assertEqual(self.p.data['events'][-1]['type'],'external-save')
 def test_manual_edit_archives_and_preserves_exact_review(self):
  g=self.create();old=copy.deepcopy(g['copies'][0]);second=copy.deepcopy(g['copies'][1])
  self.p.review(g['id'],old['id'],{'text_stars':5,'headline_stars':1,'verdict':'Winner'})
  self.p.edit_copy(g['id'],old['id'],{'primary':'A new manual primary text','headline':old['headline']})
  fresh=g['copies'][0];self.assertNotEqual(fresh['id'],old['id']);self.assertEqual(g['copies'][1],second)
  self.assertEqual(g['history'][-1]['copies'][0],old);self.assertEqual(self.p.data['reviews'][0]['primary'],old['primary'])
  self.assertEqual(fresh['headline_template'],old['headline_template']);self.assertNotEqual(fresh['template'],old['template'])
  revision=self.p.data['revision'];self.p.edit_copy(g['id'],fresh['id'],fresh);self.assertEqual(self.p.data['revision'],revision)
  with self.assertRaises(ValueError):self.p.edit_copy(g['id'],fresh['id'],{'primary':'','headline':'A'})
  reopened=flex.Project(self.root,self.library);self.assertEqual(reopened.group(g['id'])['copies'][0]['primary'],'A new manual primary text')
 def test_reports_do_not_invent_missing_observations_or_refresh_prices(self):
  g=self.create();v=self.p.video(g['video_ids'][0]);v['analysis'].update(improvements=['Test a tighter opening'],evidence=[{'time':'00:01','observation':'Fixture'}]);v['product'].update(price=12.5,price_kind='from',currency='USD')
  revision=self.p.data['revision'];report=self.p.video_report(v['id'])
  self.assertIn('Test a tighter opening',report);self.assertIn('Not recorded',report);self.assertIn('From 12.5 USD',report)
  with zipfile.ZipFile(io.BytesIO(self.p.reports_zip())) as z:
   self.assertEqual(len(z.namelist()),7);self.assertFalse(any('do-not-read' in n or '..' in n for n in z.namelist()))
   txt=z.read('groups/'+g['id'][:12]+'.txt').decode('utf-8-sig');self.assertIn(g['copies'][0]['primary'],txt)
  self.assertEqual(self.p.data['revision'],revision)
 def test_http_range_and_mutation_guard(self):
  server=flex.ThreadingHTTPServer(('127.0.0.1',0),flex.Handler);server.project=self.p;server.token='test-token'
  t=threading.Thread(target=server.serve_forever,daemon=True);t.start();base=f'http://127.0.0.1:{server.server_port}'
  try:
   for path in ['/api/reports.zip','/api/project.json','/api/video-report/'+self.ids[0]]:
    with urllib.request.urlopen(base+path) as r:self.assertEqual(r.status,200)
   req=urllib.request.Request(base+'/media/'+self.ids[0],headers={'Range':'bytes=10-19'})
   with urllib.request.urlopen(req) as r:self.assertEqual(r.status,206);self.assertEqual(len(r.read()),10)
   req=urllib.request.Request(base+'/api/scan',data=b'{}',headers={'Content-Type':'application/json'})
   with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(req)
   self.assertEqual(e.exception.code,403)
   req=urllib.request.Request(base+'/api/scan',data=json.dumps({'revision':-1}).encode(),headers={'Content-Type':'application/json','X-Project-Token':'test-token'})
   with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(req)
   self.assertEqual(e.exception.code,409)
  finally:server.shutdown();server.server_close();t.join()

if __name__=='__main__':unittest.main(verbosity=2)
