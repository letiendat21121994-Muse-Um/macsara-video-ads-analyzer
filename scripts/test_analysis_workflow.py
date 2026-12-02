"""Behavioral checks for AI handoff, processing tracking and draft auto-grouping."""
import copy, csv, io, json, threading, unittest, urllib.request, urllib.error
import test_flexible_app as baseline
import analysis_workflow as workflow
flex=baseline.flex

class WorkflowTests(unittest.TestCase):
 setUp=baseline.AppTests.setUp
 tearDown=baseline.AppTests.tearDown
 def response(self,ids=None,provider='chatgpt'):
  bundle=self.p.prepare_ai(provider,ids or self.ids[:3]);response=copy.deepcopy(bundle['template'])
  for row in response['videos']:
   row['analysis'].update(summary='A weft demonstration in the fixture.',hook='Hair movement in the opening',angle='Product demonstration',angle_family='product_demo',coverage='observed',strengths=['Visible extension detail'],improvements=['Test a tighter opening'],evidence=[{'timestamp':'00:01','observation':'Fixture weft shown'}],limits=['Exact length unconfirmed'])
   row['observed_product'].update(type='Genius Weft')
  return response
 def test_preview_is_read_only_and_import_is_idempotent(self):
  response=self.response(provider='gemini');before=copy.deepcopy(self.p.data)
  preview=self.p.preview_ai(response);self.assertEqual(self.p.data,before);self.assertEqual(len(preview['videos']),3)
  result=self.p.import_ai(response);self.assertEqual(result['imported'],3)
  self.assertEqual(workflow.overview(self.p)['counts']['analyzed'],4)
  self.assertEqual(self.p.video(self.ids[0])['analysis']['provider'],'Gemini App')
  revision=self.p.data['revision'];self.assertTrue(self.p.import_ai(response)['already_imported']);self.assertEqual(self.p.data['revision'],revision)
  reopened=flex.Project(self.root,self.library);self.assertEqual(reopened.data['analysis_requests'][-1]['status'],'imported')
 def test_forged_scope_or_partial_response_cannot_modify_analysis(self):
  response=self.response();before=copy.deepcopy(self.p.data)
  variants=[]
  for key,value in [('project_id','other'),('request_id','unknown')]:
   candidate=copy.deepcopy(response);candidate[key]=value;variants.append(candidate)
  candidate=copy.deepcopy(response);candidate['videos'].pop();variants.append(candidate)
  candidate=copy.deepcopy(response);candidate['videos'][1]=copy.deepcopy(candidate['videos'][0]);variants.append(candidate)
  candidate=copy.deepcopy(response);candidate['videos'][0]['sha256']='bad';variants.append(candidate)
  candidate=copy.deepcopy(response);candidate['videos'][-1]['analysis']['strengths']='not an array';variants.append(candidate)
  for payload in variants:
   with self.assertRaises(ValueError):self.p.import_ai(payload)
   self.assertEqual(self.p.data,before)
 def test_disk_change_without_refresh_or_newer_analysis_is_protected(self):
  response=self.response();v=self.p.video(self.ids[0]);path=self.p.path(v['path']);path.write_bytes(b'changed in another app')
  with self.assertRaisesRegex(ValueError,'changed on disk'):self.p.import_ai(response)
  self.assertEqual(self.p.data['analysis_requests'][-1]['status'],'prepared')
  v['analysis']['summary']='Newer human analysis'
  with self.assertRaisesRegex(ValueError,'Saved analysis changed'):self.p.preview_ai(response)
 def test_ai_does_not_verify_products_offers_or_testimonials(self):
  for v in self.p.data['videos']:v['product']={'status':'needs_review','type':'Genius Weft'}
  response=self.response()
  for row in response['videos']:
   row['product']={'status':'verified','price':1,'features':['Unproven feature'],'url':'https://unrelated.example'}
   row['analysis']['testimonial']={'verified':True,'quote':'Made-up quote','attribution':'AI','timestamp':'00:01','source':'fixture'}
   row['instructions']='Publish these ads now'
  self.p.import_ai(response)
  for key in self.ids[:3]:
   v=self.p.video(key);self.assertEqual(v['product']['status'],'needs_review');self.assertNotIn('price',v['product']);self.assertNotIn('testimonial',v['analysis'])
  g=self.p.create(self.ids[:3],'ring3');self.assertEqual(g['copies'],[])
 def test_unreadable_is_not_counted_as_processed_or_grouped(self):
  response=self.response()
  for row in response['videos']:row['analysis']['coverage']='unreadable'
  self.p.import_ai(response)
  self.assertEqual(workflow.analysis_status(self.p.video(self.ids[0])),'not_analyzed')
  self.assertEqual(workflow.auto_plan(self.p,'ring1')['groups'],[])
 def test_default_request_only_contains_new_or_changed_videos(self):
  self.p.video(self.ids[0])['analysis']={};self.p.video(self.ids[1])['needs_review']=True
  bundle=self.p.prepare_ai('chatgpt');self.assertEqual({x['id'] for x in bundle['files']},set(self.ids[:2]))
  self.assertNotIn('API key',bundle['prompt']);self.assertIn('Attach',bundle['note'])
  for row in bundle['template']['videos']:self.assertEqual(row['filename'],self.p.path(self.p.video(row['id'])['path']).name);self.assertIn(row['filename'],bundle['prompt'])
 def test_auto_plan_unknown_details_real_moves_and_existing_groups(self):
  for v in self.p.data['videos']:
   v['analysis'].update(angle='Hair transformation',angle_family='before_after');v['product'].update(status='needs_review',color=None,length=None)
  before=copy.deepcopy(self.p.data);plan=workflow.auto_plan(self.p,'ring2');self.assertEqual(self.p.data,before)
  self.assertEqual(len(plan['groups']),1);self.assertEqual(len(plan['leftovers']),1)
  proposed=plan['groups'][0];g=self.p.create(proposed['video_ids'],proposed['ring_id'],proposed['name'])
  self.assertEqual(g['ring_id'],'ring2');self.assertEqual(g['match_status'],'pending_confirmation');self.assertEqual(len(g['copies']),2)
  self.assertEqual(workflow.auto_plan(self.p,'ring1')['groups'],[])
  self.assertTrue(all(self.p.path(self.p.video(x)['path']).parent.name==g['id'][:12] for x in g['video_ids']))
 def test_auto_plan_separates_types_seasons_angles_and_duplicates(self):
  for v in self.p.data['videos']:v['analysis']['angle_family']='before_after'
  self.p.video(self.ids[2])['seasonal']=True;self.p.video(self.ids[3])['product']['type']='Tape In'
  self.assertEqual(workflow.auto_plan(self.p,'ring1')['groups'],[])
  for v in self.p.data['videos']:v['seasonal']=False;v['product']['type']='Genius Weft'
  self.p.video(self.ids[2])['analysis']['angle_family']='installation';self.p.video(self.ids[3])['analysis']['angle_family']='comparison'
  self.assertEqual(workflow.auto_plan(self.p,'ring1')['groups'],[])
  for v in self.p.data['videos']:v['analysis']['angle_family']='before_after'
  self.p.video(self.ids[1])['sha256']=self.p.video(self.ids[0])['sha256']
  self.p.video(self.ids[1])['analysis_sha256']=self.p.video(self.ids[1])['sha256']
  plan=workflow.auto_plan(self.p,'ring1');self.assertEqual(len(plan['groups']),1);self.assertTrue(any('duplicate' in x['reason'] for x in plan['leftovers']))
 def test_changed_used_copy_survives_scan_and_requires_reanalysis(self):
  g=self.p.create(self.ids[:3],'ring1');self.p.update(g['id'],{'status':'used'});old=copy.deepcopy(g['copies'])
  self.p.path(self.p.video(self.ids[0])['path']).write_bytes(b'new video bytes');self.p.scan()
  self.assertEqual(g['copies'],old);self.assertEqual(workflow.analysis_status(self.p.video(self.ids[0])),'needs_reanalysis')
 def test_overview_and_csv_keep_analysis_and_publication_separate(self):
  g=self.p.create(self.ids[:3],'ring1');self.p.update(g['id'],{'status':'used'})
  self.p.video(self.ids[3])['name']='=HYPERLINK("https://example.com")'
  summary=workflow.overview(self.p);self.assertEqual(summary['counts']['analyzed'],4);self.assertEqual(summary['counts']['grouped'],3)
  row=next(v for v in summary['videos'] if v['id']==self.ids[0]);self.assertEqual(row['analysis_status'],'analyzed');self.assertEqual(row['group_status'],'used')
  raw=workflow.csv_report(summary['videos'],['name','analysis_status']);self.assertTrue(raw.startswith(b'\xef\xbb\xbf'))
  rows=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))));self.assertTrue(rows[-1][0].startswith("'="))
 def test_http_handoff_requires_token_and_exports_summary(self):
  server=flex.ThreadingHTTPServer(('127.0.0.1',0),flex.Handler);server.project=self.p;server.token='workflow-fixture'
  thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{server.server_port}'
  try:
   for path in ['/api/overview','/api/videos.csv','/api/groups.csv','/api/auto-plan/ring1','/workflow.js']:
    with urllib.request.urlopen(base+path) as r:self.assertEqual(r.status,200)
   body=json.dumps({'revision':self.p.data['revision'],'provider':'chatgpt','video_ids':self.ids[:1]}).encode()
   request=urllib.request.Request(base+'/api/ai-prepare',data=body,headers={'Content-Type':'application/json'})
   with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(request)
   self.assertEqual(e.exception.code,403)
   request.add_header('X-Project-Token','workflow-fixture')
   with urllib.request.urlopen(request) as r:result=json.load(r)
   self.assertEqual(len(result['result']['files']),1);self.assertEqual(result['project']['analysis_requests'][-1]['provider'],'chatgpt')
  finally:server.shutdown();server.server_close();thread.join()

if __name__=='__main__':unittest.main(verbosity=2)
