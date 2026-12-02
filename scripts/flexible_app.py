"""Local, persistent Flexible Ads 3:2:2 workspace. Python standard library only."""
import argparse, copy, hashlib, json, mimetypes, os, re, secrets, shutil, sys
import threading, unicodedata, uuid, webbrowser, sqlite3, io, zipfile
from datetime import datetime, timezone
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse
import analysis_workflow as workflow

ASSETS = Path(__file__).resolve().parent.parent / 'assets'
VIDEO = {'.mp4', '.mov', '.m4v', '.webm', '.mkv', '.avi'}
EXCLUDED = {'đã lên ads', 'đã upload', '.ads-creators'}
RINGS = [
 {'id':'ring1','name':'Ring 1 · First Hello','intent':'Cold audience. First introduction. Lead with the desired look.', 'audience':'Cold audience, first hello','mode':'discovery'},
 {'id':'ring2','name':'Ring 2 · Second Hello','intent':'Cold audience. A distinctly different angle: product construction and practical choice, not a repeat of the first look.', 'audience':'Cold audience, a different angle','mode':'education'},
 {'id':'ring3','name':'Ring 3 · Third Hello','intent':'Use a real, verified testimonial with attribution. Never invent a customer experience.', 'audience':'Testimonial','mode':'testimonial'},
 {'id':'ring4','name':'Ring 4 · First Close','intent':'Help an interested shopper choose a product and shade. Clear purchase CTA, no invented urgency.', 'audience':'People who viewed Ring 1 + Ring 2','mode':'first_close'},
 {'id':'ring5','name':'Ring 5 · Second Close','intent':'Resolve the final product-choice question and invite purchase. No unverified guarantees.', 'audience':'People who viewed Ring 2 + Ring 3','mode':'second_close'}
]

def now(): return datetime.now(timezone.utc).isoformat()
def excluded(name): return unicodedata.normalize('NFC',name).strip().casefold() in EXCLUDED
def reparse(path):
    return path.is_symlink() or bool(getattr(path.stat(follow_symlinks=False),'st_file_attributes',0) & 0x400)
def checked_root(value):
    p=Path(value).absolute()
    for part in [p,*p.parents]:
        if excluded(part.name): raise ValueError('The source is inside an excluded folder.')
        if part.exists() and reparse(part): raise ValueError('Symlinks and junctions are not followed.')
    if not p.is_dir(): raise ValueError('Source folder does not exist.')
    return p.resolve()
def atomic(path,data):
    temp=path.with_name(path.name+'.tmp')
    with temp.open('w',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
    os.replace(temp,path)
def uid(): return uuid.uuid4().hex
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

class Project:
    def __init__(self,root,library=None):
        self.root=checked_root(root);self.directory=self.root/'.ads-creators'
        self.directory.mkdir(exist_ok=True)
        if reparse(self.directory):raise ValueError('Project state cannot be a symlink/junction.')
        self.file=self.directory/'project.json';self.journal=self.directory/'moves.json'
        self.lock=threading.RLock()
        self.library=Path(library) if library else Path.home()/'Documents'/'Codex'/'AdsCreators'/'feedback.sqlite3'
        self.library.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.library)) as db, db:db.execute('CREATE TABLE IF NOT EXISTS reviews (id TEXT PRIMARY KEY, data TEXT NOT NULL)')
        if self.file.exists():
            self.data=json.loads(self.file.read_text(encoding='utf-8'))
            if self.data.get('schema')!=2:raise ValueError('Unsupported project schema. Keep the existing project intact.')
        else:self.data={'schema':2,'id':uid(),'root':str(self.root),'revision':0,'videos':[],'groups':[],'rings':copy.deepcopy(RINGS),'reviews':[],'events':[]}
        self.recover();self.scan()

    def path(self,relative,allow_missing=False):
        p=self.root/relative
        if Path(relative).is_absolute() or '..' in Path(relative).parts:raise ValueError('Invalid relative path.')
        if any(excluded(x) for x in Path(relative).parts):raise ValueError('Excluded path.')
        for part in [p,*p.parents]:
            if part==self.root:break
            if part.exists() and reparse(part):raise ValueError('Symlinks/junctions are not allowed.')
        if not p.resolve().is_relative_to(self.root):raise ValueError('Path leaves the source folder.')
        if not allow_missing and not p.is_file():raise ValueError('Media file is missing.')
        return p

    def save(self):
        if self.file.exists():
            disk=json.loads(self.file.read_text(encoding='utf-8'))
            if disk['revision']!=self.data['revision']:raise ValueError('Project changed in another process. Reload before saving.')
        self.data['revision']+=1;self.data['updated_at']=now();atomic(self.file,self.data)
    def refresh(self):
        with self.lock:
            disk=json.loads(self.file.read_text(encoding='utf-8'))
            if disk['revision']!=self.data['revision']:self.data=disk
    def recover(self):
        if not self.journal.exists():return
        moves=json.loads(self.journal.read_text(encoding='utf-8'))['moves']
        # A committed save has the destination paths. Otherwise roll moves back.
        paths={v['path'] for v in self.data['videos']}
        if not all(m['target'] in paths for m in moves):
            for m in reversed(moves):
                s=self.path(m['source'],True);t=self.path(m['target'],True)
                if t.exists() and not s.exists():s.parent.mkdir(parents=True,exist_ok=True);t.rename(s)
        self.journal.unlink()

    def move(self,moves):
        if not moves:return
        for m in moves:
            self.path(m['source']);target=self.path(m['target'],True)
            if target.exists():raise ValueError('Destination already exists; no file was overwritten.')
        atomic(self.journal,{'moves':moves,'created_at':now()})
        done=[]
        try:
            for m in moves:
                s=self.path(m['source']);t=self.path(m['target'],True)
                t.parent.mkdir(parents=True,exist_ok=True)
                if reparse(t.parent):raise ValueError('Destination is a junction.')
                s.rename(t);done.append(m)
        except Exception:
            for m in reversed(done):self.path(m['target']).rename(self.path(m['source'],True))
            self.journal.unlink();raise

    def finish_moves(self):
        self.save()
        if self.journal.exists():self.journal.unlink()
    def video(self,key):
        return next(v for v in self.data['videos'] if v['id']==key)
    def group(self,key):return next(g for g in self.data['groups'] if g['id']==key)
    def ring(self,key):return next(r for r in self.data['rings'] if r['id']==key)

    def scan(self):
        with self.lock:
            known={v['path']:v for v in self.data['videos']}
            for v in known.values():v['missing']=True
            errors=[];skipped=[]
            def walk(folder):
                try:entries=sorted(os.scandir(folder),key=lambda e:e.name.casefold())
                except OSError as e:errors.append(str(e));return
                for e in entries:
                    if excluded(e.name):skipped.append(str(Path(e.path).relative_to(self.root)));continue
                    try:
                        p=Path(e.path)
                        if reparse(p):skipped.append(str(p.relative_to(self.root)));continue
                        if e.is_dir(follow_symlinks=False):walk(p);continue
                        if p.suffix.lower() not in VIDEO:continue
                        rel=str(p.relative_to(self.root));stat=p.stat();v=known.get(rel)
                        if v is None:
                            v={'id':uid(),'path':rel,'original_path':rel,'name':p.name,'analysis':{},'product':{},'seasonal':False}
                            self.data['videos'].append(v)
                        if (v.get('bytes'),v.get('mtime_ns'))!=(stat.st_size,stat.st_mtime_ns):
                            new_hash=digest(p)
                            if v.get('sha256') and v['sha256']!=new_hash:
                                v['analysis']={};v['product']={};v['needs_review']=True
                            v.update(sha256=new_hash,bytes=stat.st_size,mtime_ns=stat.st_mtime_ns)
                        v['missing']=False
                    except OSError as error:errors.append(str(error))
            walk(self.root)
            self.data['scan']={'at':now(),'errors':errors,'skipped':skipped}
            # External removals from an active group also dissolve it below 3.
            for g in list(self.data['groups']):
                present=[x for x in g['video_ids'] if not self.video(x).get('missing')]
                if len(present)<3:self.dissolve(g['id'],save=False)
                elif any(self.video(x).get('needs_review') for x in present):
                    if g['status']=='draft':self.archive(g);g['copies']=[]
                    g['generation_status']='Video changed; re-analyze and review copy before reuse.'
            self.save()
            return self.data

    def import_analysis(self,payload):
        with self.lock:
            if not isinstance(payload,dict) or not isinstance(payload.get('videos'),list):raise ValueError('Expected a videos array.')
            checked=[];seen=set()
            for row in payload['videos']:
                if not isinstance(row,dict):raise ValueError('Invalid video record.')
                v=next((v for v in self.data['videos'] if v['id']==row.get('id') or v['path']==row.get('path')),None)
                if not v or v['id'] in seen:raise ValueError('Analysis references an unknown or repeated video.')
                seen.add(v['id'])
                if row.get('id') and row['id']!=v['id']:raise ValueError('Video ID/path conflict.')
                if row.get('path') and row['path']!=v['path']:raise ValueError('Video ID/path conflict.')
                if row.get('sha256')!=v['sha256']:raise ValueError('Media changed since analysis; analyze the current file.')
                p=row.get('product',{});a=row.get('analysis',{})
                if not isinstance(p,dict) or not isinstance(a,dict):raise ValueError('Product and analysis must be objects.')
                if p.get('status')=='verified' and not all(p.get(k) for k in ['type','color','url','verified_at','match_note']):raise ValueError('Verified matches need type, color, source, timestamp and match evidence.')
                for key in ['url','collection_url']:
                    if p.get(key) and (not isinstance(p[key],str) or not p[key].startswith('https://shop.macsarahair.com/')):raise ValueError('Use verified official Macsara URLs.')
                if p.get('price') is not None:
                    if isinstance(p['price'],bool) or not isinstance(p['price'],(int,float)) or not 0<=p['price']<float('inf'):raise ValueError('Invalid price.')
                    if not all(p.get(x) for x in ['currency','verified_at','url','price_kind']):raise ValueError('Price needs currency, source, timestamp and exact/from label.')
                    if p['price_kind']=='exact' and not p.get('variant_id'):raise ValueError('Exact price requires a verified variant ID.')
                    if p['price_kind'] not in ['exact','from']:raise ValueError('Price kind must be exact or from.')
                checked.append((v,copy.deepcopy({'analysis':a,'product':p,'seasonal':bool(row.get('seasonal',False))})))
            changed=set()
            for v,incoming in checked:
                if any(v.get(k)!=value for k,value in incoming.items()):changed.add(v['id'])
                v.update(**incoming,needs_review=False,analysis_sha256=v['sha256'])
                if v['id'] in changed or not v.get('analyzed_at'):v['analyzed_at']=now()
            for g in self.data['groups']:
                if not changed.intersection(g['video_ids']):continue
                if g['status']=='draft':self.generate(g)
                else:g['generation_status']='Analysis updated. Review existing used/live copy before explicitly regenerating.'
            self.save()

    def prepare_ai(self,provider,ids=None):
        request,bundle=workflow.prepare_request(self,provider,uid(),now(),ids)
        request['bundle']=bundle
        self.data.setdefault('analysis_requests',[]).append(request)
        self.data['analysis_requests']=self.data['analysis_requests'][-20:]
        self.save();return bundle

    def preview_ai(self,payload):
        result=workflow.validate_response(self,payload,check_file=False)
        return {'already_imported':result['already_imported'],'videos':[{'id':r['id'],'name':self.video(r['id'])['name'],'summary':r['analysis']['summary'],'type':r['product'].get('type'),'coverage':r['analysis']['coverage'],'product_status':r['product'].get('status','needs_review')} for r in result['rows']]}

    def import_ai(self,payload):
        result=workflow.validate_response(self,payload)
        if result['already_imported']:return {'already_imported':True,'imported':0}
        result['request'].update(status='imported',response_hash=result['response_hash'],imported_at=now())
        self.import_analysis({'videos':result['rows']})
        return {'already_imported':False,'imported':len(result['rows'])}

    def compatible(self,videos):
        ps=[v.get('product',{}) for v in videos]
        if not all(p.get('status')=='verified' and p.get('type') and p.get('color') for p in ps):return False
        return len({(p['type'],p['color'],p.get('length') or 'unknown',v['seasonal']) for p,v in zip(ps,videos)})==1

    def preview_compatible(self,videos):
        # Draft preview is an editorial grouping, not an assertion of a SKU match.
        types={v.get('product',{}).get('type') for v in videos if v.get('product',{}).get('type')}
        return len(types)<=1 and len({bool(v.get('seasonal')) for v in videos})==1

    def create(self,ids,ring_id,name=''):
        with self.lock:
            if len(ids)!=3 or len(set(ids))!=3:raise ValueError('Select exactly three different videos.')
            self.ring(ring_id)
            used={x for g in self.data['groups'] for x in g['video_ids']}
            vs=[self.video(x) for x in ids]
            if used.intersection(ids) or any(v.get('missing') for v in vs):raise ValueError('Video is unavailable or already grouped.')
            if len({v['sha256'] for v in vs})!=3:raise ValueError('Duplicate media cannot fill multiple creative slots.')
            if not self.preview_compatible(vs):raise ValueError('Choose videos with compatible extension types and seasonal context for a draft preview.')
            gid=uid();folder=Path('Flexible Ads')/gid[:12]
            moves=[{'source':v['path'],'target':str(folder/(v['id'][:6]+'_'+v['name']))} for v in vs]
            self.move(moves)
            for v,m in zip(vs,moves):v['path']=m['target']
            g={'id':gid,'name':name.strip() or self.ring(ring_id)['name'],'ring_id':ring_id,'video_ids':ids,'status':'draft','published_on':'','campaign':'','adset':'','copies':[],'history':[],'created_at':now()}
            self.data['groups'].append(g);self.generate(g);self.finish_moves();return g

    def archive(self,g):
        if g.get('copies'):g['history'].append({'ring_id':g['ring_id'],'copies':copy.deepcopy(g['copies']),'at':now()})
    def dissolve(self,gid,save=True):
        g=self.group(gid);moves=[]
        for x in g['video_ids']:
            v=self.video(x)
            if v.get('missing'):continue
            target=self.path(v['original_path'],True)
            if target.exists():target=target.with_name(target.stem+'-returned-'+uid()[:6]+target.suffix)
            moves.append({'source':v['path'],'target':str(target.relative_to(self.root))})
        self.move(moves)
        for m in moves:next(v for v in self.data['videos'] if v['path']==m['source'])['path']=m['target']
        self.data['events'].append({'type':'dissolved','group':copy.deepcopy(g),'at':now()})
        self.data['groups'].remove(g)
        self.finish_moves()
        # Remove only empty app-owned directories; never delete user files.
        folder=self.root/'Flexible Ads'/gid[:12]
        if folder.is_dir() and not reparse(folder):
            try:folder.rmdir()
            except OSError:pass

    def update(self,gid,values):
        with self.lock:
            g=self.group(gid)
            ring_id=values.get('ring_id',g['ring_id']);self.ring(ring_id)
            changed=ring_id!=g['ring_id']
            if changed:self.archive(g)
            for k in ['name','published_on','campaign','adset']:
                if k in values:g[k]=str(values[k]).strip()
            if values.get('status','draft') not in ['draft','used','live']:raise ValueError('Invalid status.')
            g['status']=values.get('status',g['status'])
            if g['status']=='live' and not all(g[k] for k in ['published_on','campaign','adset']):raise ValueError('Live groups require ad date, Campaign and Adset.')
            if g['published_on']:
                datetime.strptime(g['published_on'],'%Y-%m-%d')
            g['ring_id']=ring_id
            if changed:self.generate(g,archive=False)
            self.save()

    def edit_copy(self,gid,copy_id,values):
        """A manual revision is a new asset; ratings stay with the exact old text."""
        with self.lock:
            g=self.group(gid);c=next(c for c in g['copies'] if c['id']==copy_id)
            primary=values.get('primary');headline=values.get('headline')
            if not isinstance(primary,str) or not isinstance(headline,str):raise ValueError('Text and headline must be text.')
            primary=primary.strip();headline=headline.strip()
            if not primary or not headline or len(primary)>10000 or len(headline)>500:raise ValueError('Enter both fields (text up to 10,000 characters; headline up to 500).')
            if primary==c['primary'] and headline==c['headline']:return
            self.archive(g)
            fresh=copy.deepcopy(c);fresh.update(id=uid(),primary=primary,headline=headline,generated_at=now(),engine='manual-edit')
            # Preserve the unchanged field's pattern, not a rating for the changed wording.
            if primary!=c['primary']:fresh['template']='manual:'+fresh['id']
            if headline!=c['headline']:fresh['headline_template']='manual:'+fresh['id']
            fresh['learning']={'reviews':0,'text':0,'headline':0}
            g['copies'][g['copies'].index(c)]=fresh;self.save()

    def video_report(self,video_id):
        v=self.video(video_id);a=v.get('analysis',{});p=v.get('product',{})
        def readable(value):
            if isinstance(value,list):return '\n'.join('- '+readable(x) for x in value) or 'Not recorded'
            if isinstance(value,dict):return json.dumps(value,ensure_ascii=False,indent=2)
            return str(value) if value not in [None,''] else 'Not recorded'
        lines=['MACSARA · VIDEO ANALYSIS',v['name'],'','Original file: '+v['original_path'],'Current file: '+v['path'],'Media SHA-256: '+v['sha256'],'Report exported: '+now(),'','CONTENT',readable(a.get('summary')),'','HOOK',readable(a.get('hook')),'','ANGLE',readable(a.get('angle')),'','STRENGTHS',readable(a.get('strengths')),'','META ADS IMPROVEMENTS / TEST IDEAS',readable(a.get('improvements')),'','EVIDENCE / TIMESTAMPS',readable(a.get('evidence')),'','LIMITS / PENDING CONFIRMATION',readable(a.get('limits')),'','PRODUCT MATCH','Status: '+str(p.get('status','needs_review')),'Type: '+readable(p.get('type')),'Title / candidate: '+readable(p.get('title')),'Color: '+readable(p.get('color')),'Length: '+readable(p.get('length')),'Match evidence: '+readable(p.get('match_note')),'Product: '+readable(p.get('url')),'Collection: '+readable(p.get('collection_url'))]
        if p.get('price') is not None:lines+=['Last checked price: '+('From ' if p.get('price_kind')=='from' else '')+str(p.get('price'))+' '+str(p.get('currency','')),'Price checked: '+str(p.get('verified_at','Unknown'))]
        lines+=['','Analysis comes from saved observations. Exporting does not watch or transcribe the video, verify a SKU, or refresh a price. Missing observations stay unrecorded; editorial suggestions are not performance results.']
        return '\n'.join(lines)+'\n'

    def group_report(self,gid):
        g=self.group(gid);lines=['MACSARA · FLEXIBLE ADS 3:2:2',g['name'],self.ring(g['ring_id'])['name'],'Status: '+g['status'],'Campaign: '+g['campaign'],'Adset: '+g['adset'],'Ad date: '+g['published_on'],g.get('match_note',''),'','VIDEOS']
        lines += [self.video(x)['name']+' | '+self.video(x)['path'] for x in g['video_ids']]
        for i,c in enumerate(g['copies'],1):lines+=['','PRIMARY TEXT '+str(i),c['primary'],'','HEADLINE '+str(i),c['headline']]
        if not g['copies']:lines+=['',g['generation_status']]
        lines+=['','Two texts and two headlines can mix independently in Flexible delivery. No fixed pairing or publishing is implied.']
        return '\n'.join(lines)+'\n'

    def reports_zip(self):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as archive:
            for v in self.data['videos']:
                # Stable ID disambiguates equal filenames in separate creative folders.
                archive.writestr('videos/'+Path(v['name']).stem+'-'+v['id'][:8]+'.txt',self.video_report(v['id']).encode('utf-8-sig'))
            for g in self.data['groups']:archive.writestr('groups/'+g['id'][:12]+'.txt',self.group_report(g['id']).encode('utf-8-sig'))
            summary=workflow.overview(self)
            archive.writestr('video-overview.csv',workflow.csv_report(summary['videos'],['name','analysis_status','analyzed_at','provider','group','group_status','ring','type','product_status','duplicate','path']))
            archive.writestr('group-overview.csv',workflow.csv_report(summary['groups'],['name','ring','status','video_count','primary_texts','headlines','match_status','campaign','adset','published_on','videos']))
        return out.getvalue()

    def learning(self,product_type,ring_id):
        with closing(sqlite3.connect(self.library)) as db, db:all_rows=[json.loads(row[0]) for row in db.execute('SELECT data FROM reviews')]
        merged={r['id']:r for r in [*all_rows,*self.data['reviews']]}
        rows=[r for r in merged.values() if r['product_type']==product_type and r['ring_id']==ring_id and r.get('ring_intent',self.ring(ring_id)['intent'])==self.ring(ring_id)['intent']]
        scores={}
        for r in rows:
            verdict={'Winner':2,'Good':1,'Average':0,'Poor':-2}.get(r.get('verdict'))
            for field,key in [('text','text_stars'),('headline','headline_stars')]:
                points=[]
                if r.get(key):points.append(r[key]-3)
                if verdict is not None:points.append(verdict)
                if points:
                    template=r.get('headline_template',r['template']) if field=='headline' else r['template']
                    bucket=scores.setdefault(template,{'text':[0,0],'headline':[0,0]})[field]
                    bucket[0]+=sum(points)/len(points);bucket[1]+=1
        return {k:{field:round(total/max(count,1),3) for field,(total,count) in v.items()}|{'reviews':max(v['text'][1],v['headline'][1])} for k,v in scores.items()}

    def generate(self,g,archive=True):
        if archive:self.archive(g)
        vs=[self.video(x) for x in g['video_ids']];ring=self.ring(g['ring_id'])
        if ring.get('needs_configuration'):
            g['copies']=[];g['generation_status']='Ring meaning changed. Ask Codex to configure its copy rules.';return
        if len(vs)!=3 or not self.preview_compatible(vs):
            g['copies']=[];g['generation_status']='Video type/context needs editorial review.';return
        confirmed=self.compatible(vs)
        g['match_status']='verified' if confirmed else 'pending_confirmation'
        g['match_note']='Verified common product details.' if confirmed else 'Draft preview · exact shade, length, SKU and price are pending confirmation. Copy omits unverified specifics.'
        p=copy.deepcopy(vs[0].get('product',{}))
        p['type']=next((v.get('product',{}).get('type') for v in vs if v.get('product',{}).get('type')),'Hair')
        g['product_type']=p['type']
        product=(p.get('title') or ('Macsara '+p['type']+' Hair Extensions')) if confirmed else ('Macsara Hair Extensions' if p['type']=='Hair' else 'Macsara '+p['type']+' Hair Extensions')
        # Use only facts verified for all three media/product matches.
        features=set(p.get('features',[]))
        for v in vs[1:]:features.intersection_update(v['product'].get('features',[]))
        facts=sorted(features)[:3] if confirmed else []
        seasonal='holiday ' if vs[0]['seasonal'] else ''
        context='this Christmas' if vs[0]['seasonal'] else 'your next look'
        mode=ring['mode'];testimonials=[]
        for v in vs:
            t=v['analysis'].get('testimonial')
            if t and t.get('verified') and all(t.get(k) for k in ['quote','attribution','source','timestamp']):testimonials.append(t)
        if mode=='testimonial' and not testimonials:
            g['copies']=[];g['generation_status']='Ring 3 needs a real verified testimonial, attribution and source timestamp.';return
        # Deliberately distinct angle families; learning only reorders within the selected Ring.
        library={
          'discovery': [('look','Your next hair look starts here ✨👑','Discover '+product+' for '+seasonal+'length and fullness.','Meet Your Next Hair Look'),('movement','More length. More room to style ✨🤍','Explore '+product+' as you plan '+context+'.','Length With Beautiful Possibilities')],
          'education':[('construction','Beautiful hair starts with the details ✨👑','Take a closer look at '+product+' and choose the right method with your stylist.','A Closer Look at the Details'),('choice','One hair goal. A choice made for you ✨🤍','Start with your shade, length and styling plans. Explore '+product+'.','Find the Method for Your Hair Goals')],
          'first_close':[('shade','Found your next hair inspiration? ✨👑','Choose your shade and length in '+product+' and plan your '+seasonal+'look.','Choose Your Shade & Length'),('plan','Bring your next hair look closer ✨🤍','Explore '+product+' and make your next product choice with your stylist.','Explore Your Hair Options')],
          'second_close':[('details','Ready to choose the details? ✨👑','Revisit '+product+' and check the shade, length and application method for your look.','Check the Details. Choose Your Look.'),('finish','Your next look deserves a thoughtful choice ✨🤍','Find the right option in '+product+' for '+context+'.','Find Your Next Hair Look')]
        }
        extras={
          'discovery':[('style','Make room for your next hair inspiration ✨🤍','Explore '+product+' for '+context+'.','Your Next Styling Inspiration'),('fullness','A little extra fullness to make it yours ✨👑','Get to know '+product+' and explore the possibilities.','Explore a Fuller-Looking Finish')],
          'education':[('method','Start with the method, then the look ✨🤍','Explore '+product+' with your stylist and plan the right application.','Choose Your Method With a Stylist'),('shade-detail','The details make the hair look yours ✨👑','Compare shade and length options in '+product+' before choosing.','Compare Shade & Length Options')],
          'first_close':[('select','Your inspiration, your next choice ✨🤍','Take a closer look at '+product+' and select the details for your look.','Find the Details for Your Look'),('shop','Take the next step toward your hair look ✨👑','Shop '+product+' and choose your shade and length with care.','Shop Your Next Hair Look')],
          'second_close':[('method-check','A clear choice starts with the right method ✨🤍','Check '+product+' with your stylist before selecting your shade and length.','Check Your Method & Shade'),('options-check','One last look at the options ✨👑','Compare the available options in '+product+' for '+context+'.','Compare Options. Choose Your Look.')]
        }
        for key,rows in extras.items():library[key].extend(rows)
        if mode=='testimonial':
            t=testimonials[0];quote=t['quote'].strip();attribution=t['attribution'].strip()
            options=[('review','A real hair story, in their words ✨🤍','“'+quote+'”\n— '+attribution+'\nExplore '+product+'.','A Real Hair Story'),('review-details','See the story behind the look ✨👑','Discover '+product+'.\n“'+quote+'”\n— '+attribution,'Discover the Hair Behind the Story')]
        else:options=library[mode]
        learning=self.learning(p['type'],ring['id'])
        heads=sorted(options,key=lambda x:learning.get(x[0],{}).get('headline',0),reverse=True)
        options=sorted(options,key=lambda x:learning.get(x[0],{}).get('text',0),reverse=True)
        # No price/discount/urgency is inserted into copy by this local engine.
        copies=[]
        for index,(template,hook,intro,_) in enumerate(options[:2]):
            headline_template,_,_,headline=heads[index]
            bullets=facts[:2] or ['Explore shade and length options','Choose an application method with your stylist']
            primary=hook+'\n'+intro+'\n'+'\n'.join('✔️ '+f for f in bullets)
            if mode in ['first_close','second_close']:primary+='\nShop the collection and choose your next look.'
            copies.append({'id':uid(),'primary':primary,'headline':headline,'template':template,'headline_template':headline_template,'generated_at':now(),'engine':'local-ring-rules','learning':learning.get(template,{'reviews':0,'text':0,'headline':0})})
        g['copies']=copies;g['generation_status']='ready';g['generated_ring']=ring['id']

    def review(self,gid,copy_id,values):
        with self.lock:
            g=self.group(gid);c=next(c for c in g['copies'] if c['id']==copy_id)
            verdict=values.get('verdict','')
            if verdict not in ['','Winner','Good','Average','Poor']:raise ValueError('Invalid verdict.')
            stars={}
            for k in ['text_stars','headline_stars']:
                x=values.get(k)
                if x not in [None,''] and (isinstance(x,bool) or not isinstance(x,int) or not 1<=x<=5):raise ValueError('Stars must be 1–5, or blank.')
                stars[k]=x or None
            metrics={}
            for k in ['ctr','cpc','conversions','roas','spend']:
                x=values.get('metrics',{}).get(k)
                if x is not None and (isinstance(x,bool) or not isinstance(x,(int,float)) or not 0<=x<float('inf')):raise ValueError('Metrics must be non-negative finite numbers, or blank.')
                if k=='ctr' and x is not None and x>100:raise ValueError('CTR is a percentage from 0 to 100.')
                metrics[k]=x
            scope=values.get('scope','group')
            if scope not in ['group','pair-reported']:raise ValueError('Choose a valid metric scope.')
            old=next((r for r in self.data['reviews'] if r['copy_id']==copy_id),None)
            row={'id':old['id'] if old else uid(),'group_id':gid,'copy_id':copy_id,'ring_id':g['ring_id'],'product_type':g.get('product_type') or self.video(g['video_ids'][0])['product'].get('type') or 'Hair','primary':c['primary'],'headline':c['headline'],'template':c['template'],'verdict':verdict,**stars,'metrics':metrics,'scope':scope,'notes':str(values.get('notes','')),'from':values.get('from',''),'to':values.get('to',''),'attribution':values.get('attribution',''),'currency':values.get('currency','USD'),'at':now()}
            if old:self.data['reviews'][self.data['reviews'].index(old)]=row
            else:self.data['reviews'].append(row)
            row['ring_intent']=self.ring(g['ring_id'])['intent'];row['headline_template']=c.get('headline_template',c['template'])
            self.save()
            with closing(sqlite3.connect(self.library)) as db, db:db.execute('INSERT OR REPLACE INTO reviews VALUES (?,?)',(row['id'],json.dumps(row,ensure_ascii=False)))

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def allowed(self):
        expected=f'127.0.0.1:{self.server.server_port}'
        return self.headers.get('Host')==expected and self.headers.get('Origin') in [None,'http://'+expected]
    def send(self,status,raw,mime='application/json'):
        if isinstance(raw,(dict,list)):raw=json.dumps(raw,ensure_ascii=False).encode()
        if isinstance(raw,str):raw=raw.encode()
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        if not self.allowed():return self.send(403,{'error':'Local access only.'})
        route=urlparse(self.path).path;p=self.server.project
        if route=='/api/state':
            p.refresh();return self.send(200,{'project':p.data,'token':self.server.token,'overview':workflow.overview(p)})
        if route in ['/api/overview','/api/videos.csv','/api/groups.csv'] or route.startswith(('/api/auto-plan/','/api/analysis-request/')):
            try:
                with p.lock:
                    p.refresh();summary=workflow.overview(p)
                    if route=='/api/overview':return self.send(200,summary)
                    if route.startswith('/api/auto-plan/'):return self.send(200,workflow.auto_plan(p,route.removeprefix('/api/auto-plan/')))
                    if route.startswith('/api/analysis-request/'):
                        request=next(r for r in p.data.get('analysis_requests',[]) if r['id']==route.removeprefix('/api/analysis-request/'))
                        return self.send(200,request['bundle'])
                    kind='videos' if route=='/api/videos.csv' else 'groups'
                    columns=(['name','analysis_status','analyzed_at','provider','group','group_status','ring','type','product_status','duplicate','path'] if kind=='videos' else ['name','ring','status','video_count','primary_texts','headlines','match_status','campaign','adset','published_on','videos'])
                    return self.send(200,workflow.csv_report(summary[kind],columns),'text/csv; charset=utf-8')
            except (ValueError,StopIteration):return self.send(404,{'error':'Record unavailable.'})
        if route in ['/api/project.json','/api/reports.zip'] or route.startswith(('/api/video-report/','/api/group-report/')):
            try:
                with p.lock:
                    p.refresh()
                    if route=='/api/project.json':return self.send(200,p.data)
                    if route=='/api/reports.zip':return self.send(200,p.reports_zip(),'application/zip')
                    kind,key=route.removeprefix('/api/').split('/',1)
                    report=p.video_report(key) if kind=='video-report' else p.group_report(key)
                    return self.send(200,report,'text/plain; charset=utf-8')
            except (ValueError,StopIteration):return self.send(404,{'error':'Record unavailable.'})
        if route.startswith('/media/'):
            try:
                v=p.video(unquote(route[7:]));f=p.path(v['path']);size=f.stat().st_size
                start,end=0,size-1;status=200
                request=self.headers.get('Range')
                if request:
                    match=re.fullmatch(r'bytes=(\d*)-(\d*)',request)
                    if not match or not any(match.groups()):return self.send(416,b'')
                    if match[1]:start=int(match[1]);end=int(match[2]) if match[2] else size-1
                    else:start=max(0,size-int(match[2]))
                    end=min(end,size-1);status=206
                    if start>end or start>=size:return self.send(416,b'')
                self.send_response(status);self.send_header('Content-Type',mimetypes.guess_type(f.name)[0] or 'video/mp4');self.send_header('Content-Length',str(end-start+1));self.send_header('Accept-Ranges','bytes')
                if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
                self.end_headers()
                with f.open('rb') as stream:
                    stream.seek(start);remaining=end-start+1
                    while remaining:
                        chunk=stream.read(min(1024*1024,remaining))
                        if not chunk:break
                        self.wfile.write(chunk);remaining-=len(chunk)
                return
            except (ValueError,StopIteration,FileNotFoundError):return self.send(404,{'error':'Media unavailable.'})
        asset={'/':'flexible.html','/app.js':'flexible.js','/app.css':'flexible.css','/workflow.js':'workflow.js'}.get(route)
        if asset:return self.send(200,(ASSETS/asset).read_bytes(),mimetypes.guess_type(asset)[0] or 'text/plain')
        self.send(404,{'error':'Not found.'})
    def do_POST(self):
        if not self.allowed() or self.headers.get('X-Project-Token')!=self.server.token:return self.send(403,{'error':'Reload this local workspace before saving.'})
        try:
            length=int(self.headers.get('Content-Length','0'))
            if length>4*1024*1024:raise ValueError('Request too large.')
            values=json.loads(self.rfile.read(length));p=self.server.project
            with p.lock:
                p.refresh()
                if values.pop('revision',None)!=p.data['revision']:return self.send(409,{'error':'This project changed in another tab. Reload before editing.'})
                before=copy.deepcopy(p.data)
                try:
                    route=urlparse(self.path).path;result=None
                    if route=='/api/scan':p.scan()
                    elif route=='/api/create':p.create(values['video_ids'],values['ring_id'],values.get('name',''))
                    elif route=='/api/update':p.update(values['id'],values['values'])
                    elif route=='/api/dissolve':p.dissolve(values['id'])
                    elif route=='/api/remove-video':p.dissolve(values['id']) # 3 -> 2 always dissolves, returning all files.
                    elif route=='/api/regenerate':p.generate(p.group(values['id']));p.save()
                    elif route=='/api/review':p.review(values['id'],values['copy_id'],values['values'])
                    elif route=='/api/edit-copy':p.edit_copy(values['id'],values['copy_id'],values['values'])
                    elif route=='/api/ai-prepare':result=p.prepare_ai(values['provider'],values.get('video_ids'))
                    elif route=='/api/ai-preview':result=p.preview_ai(values['response'])
                    elif route=='/api/ai-import':result=p.import_ai(values['response'])
                    elif route=='/api/open-group':
                        folder=p.root/'Flexible Ads'/p.group(values['id'])['id'][:12]
                        if folder.is_dir() and not reparse(folder):os.startfile(str(folder))
                    elif route=='/api/open-video':os.startfile(str(p.path(p.video(values['id'])['path'])))
                    elif route=='/api/ring':
                        r=p.ring(values['id']);r['name']=str(values['name']).strip();r['intent']=str(values['intent']).strip()
                        # Rename preserves the configured meaning; changing meaning needs Codex analysis.
                        if values.get('meaning_changed'):r['needs_configuration']=True
                        p.save()
                    else:raise ValueError('Unknown action.')
                except Exception:
                    p.data=before;p.recover();raise
            self.send(200,{'project':p.data,'token':self.server.token,'overview':workflow.overview(p),'result':result})
        except (ValueError,KeyError,StopIteration,OSError) as error:self.send(400,{'error':str(error) or 'Invalid record.'})

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['init','import','serve','export','auto-group'])
    parser.add_argument('--root',required=True);parser.add_argument('--analysis');parser.add_argument('--out');parser.add_argument('--port',type=int,default=0);parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args();p=Project(args.root)
    if args.command=='import':p.import_analysis(json.loads(Path(args.analysis).read_text(encoding='utf-8-sig')))
    elif args.command=='auto-group':
        plan=workflow.auto_plan(p,'ring1')
        for group in plan['groups']:p.create(group['video_ids'],group['ring_id'],group['name'])
        print(json.dumps({'created':len(plan['groups']),'leftovers':plan['leftovers']},ensure_ascii=False))
    if args.command=='export':
        if not args.out:raise ValueError('--out required')
        atomic(Path(args.out),p.data)
    elif args.command=='serve':
        server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler);server.project=p;server.token=secrets.token_urlsafe(32)
        url=f'http://127.0.0.1:{server.server_port}/';print(url,flush=True)
        if not args.no_browser:webbrowser.open(url)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
        finally:server.server_close()
    else:print(json.dumps({'videos':len(p.data['videos']),'groups':len(p.data['groups']),'state':str(p.file)},ensure_ascii=False))
if __name__=='__main__':main()
