// The two AI apps share one local, reviewed JSON handoff. No SDK or API calls.
const aiSelected=new Set();let previewText='',previewRevision=null,autoPlan=null,workflowBusy=false;
const statusLabel={analyzed:'Processed — analysis saved',not_analyzed:'Not analyzed',needs_reanalysis:'Needs re-analysis',missing:'Missing'};
const productStatusLabel=value=>value==='verified'?'Verified match':'Pending confirmation';
const displayTime=value=>value?new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Ho_Chi_Minh',dateStyle:'medium',timeStyle:'short'}).format(new Date(value)):'—';
function table(headers,rows){return `<table><thead><tr>${headers.map(h=>`<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.length?rows.map(row=>`<tr>${row.map(x=>`<td>${x}</td>`).join('')}</tr>`).join(''):`<tr><td colspan="${headers.length}">No matching records.</td></tr>`}</tbody></table>`;}
function showBundle(bundle){$('#ai-prompt').value=bundle.prompt;$('#ai-files').innerHTML='<p>Attach these local files yourself. The prompt cannot access their paths.</p><ul>'+bundle.files.map(f=>`<li><strong>${esc(f.filename)}</strong><br><code>${esc(state.root+'\\'+f.local_path)}</code></li>`).join('')+'</ul>';}
function clearAiPreview(){previewText='';previewRevision=null;$('#ai-import').disabled=true;$('#ai-preview-result').textContent='';}
function renderWorkflow(){
 if(!state||!summary)return;
 const ids=new Set(state.videos.map(v=>v.id));for(const id of aiSelected)if(!ids.has(id))aiSelected.delete(id);
 $('#ai-selection-count').textContent=`${aiSelected.size} / 10 selected`;
 $('#ai-video-list').innerHTML=summary.videos.filter(v=>matches(v)).map(v=>`<label><span><input type="checkbox" data-ai-video="${esc(v.id)}" ${aiSelected.has(v.id)?'checked':''} ${v.analysis_status==='missing'?'disabled':''}> ${esc(v.name)}</span><small>${esc(statusLabel[v.analysis_status])} · ${esc(v.group||'Ungrouped')}</small></label>`).join('');
 const requests=state.analysis_requests||[];
 $('#ai-history').innerHTML=requests.slice(-5).reverse().map(r=>`<p><button data-ai-request="${esc(r.id)}">Load prompt</button> ${esc(r.bundle?.provider||r.provider)} · ${esc(displayTime(r.created_at))} · ${esc(r.status)} · ${Object.keys(r.manifest).length} video(s)</p>`).join('')||'<p>No analysis requests prepared yet.</p>';
 if(!$('#ai-prompt').value&&requests.length)showBundle(requests.at(-1).bundle);
 $('#auto-ring').innerHTML=options(state.rings,$('#auto-ring').value||'ring1');
 if(autoPlan&&autoPlan.revision!==state.revision){autoPlan=null;$('#auto-plan').innerHTML='<p class="warning">Project changed. Preview Auto Group again before applying.</p>';}
 $('#auto-apply').disabled=workflowBusy||!autoPlan?.groups.length;
 const counts=summary.counts;
 $('#overview-counts').innerHTML=[['Total videos',counts.total],['Processed',counts.analyzed||0],['Need analysis',(counts.not_analyzed||0)+(counts.needs_reanalysis||0)],['Grouped videos',counts.grouped],['Groups',counts.groups]].map(([k,v])=>`<div class="stat"><strong>${v}</strong><span>${k}</span></div>`).join('');
 const analysisFilter=$('#overview-analysis').value,groupFilter=$('#overview-group').value;
 const videos=summary.videos.filter(v=>matches(v)&&(analysisFilter==='all'||v.analysis_status===analysisFilter)&&(groupFilter==='all'||v.group_status===groupFilter));
 $('#overview-videos').innerHTML=table(['Video','Analysis','Group / Ring','Publication','Product','Last analyzed'],videos.map(v=>[`${esc(v.name)}${v.duplicate?'<br><span class="badge">Duplicate bytes</span>':''}`,`${esc(statusLabel[v.analysis_status])}<br><small>${esc(v.provider)}</small>`,`${esc(v.group||'Ungrouped')}<br><small>${esc(v.ring)}</small>`,esc(v.group_status),`${esc(v.type)}<br><small>${esc(productStatusLabel(v.product_status))}</small>`,esc(v.analyzed_at?displayTime(v.analyzed_at):(v.analysis_status==='analyzed'?'Saved before timestamp tracking':'—'))]));
 $('#overview-groups').innerHTML=table(['Group','Ring','Videos / texts / headlines','Status','Campaign / Adset','Ad date'],summary.groups.filter(g=>matches(g)).map(g=>[esc(g.name),esc(g.ring),`${g.video_count} / ${g.primary_texts} / ${g.headlines}`,`${esc(g.status)}<br><small>${esc(productStatusLabel(g.match_status))}</small>`,`${esc(g.campaign||'—')}<br>${esc(g.adset||'—')}`,esc(g.published_on||'—')]));
}
function parseAiResponse(){let text=$('#ai-response').value.trim();if(text.startsWith('```'))text=text.replace(/^```(?:json)?\s*/i,'').replace(/\s*```$/,'');if(text.length>3*1024*1024)throw Error('Response is too large. Use a batch of up to 10 videos.');return JSON.parse(text);}
async function previewAuto(){try{const r=await fetch('/api/auto-plan/'+$('#auto-ring').value);const d=await r.json();if(!r.ok)throw Error(d.error);if(d.revision!==state.revision){await load();throw Error('Project changed. Preview Auto Group again.');}autoPlan=d;$('#auto-plan').innerHTML=`<h3>${d.groups.length} proposed group(s)</h3>${d.groups.map((g,i)=>`<article class="workflow-panel"><h3>${i+1}. ${esc(g.name)}</h3><p>${esc(g.reason)} · ${esc(productStatusLabel(g.match_status))}</p><ul>${g.video_ids.map(id=>`<li>${esc(video(id).name)}</li>`).join('')}</ul>${g.ring_id==='ring3'?'<p class="warning">Ring 3 copy requires a separately verified real testimonial.</p>':''}</article>`).join('')}<h3>${d.leftovers.length} left in pool</h3>${d.leftovers.map(v=>`<p><strong>${esc(v.name)}</strong> — ${esc(v.reason)}</p>`).join('')}<p class="small">Preview does not move files. Applying creates each group separately; if one fails, completed groups stay saved and remaining videos stay in the pool.</p>`;$('#auto-apply').textContent=`Create ${d.groups.length} groups & move videos`;$('#auto-apply').disabled=!d.groups.length;message('Auto Group preview ready. No files moved.');}catch(e){autoPlan=null;$('#auto-apply').disabled=true;message(e.message);}}
document.addEventListener('change',async e=>{
 if(e.target.dataset.aiVideo){if(e.target.checked){if(aiSelected.size===10){e.target.checked=false;return message('Choose at most 10 videos.');}aiSelected.add(e.target.dataset.aiVideo);}else aiSelected.delete(e.target.dataset.aiVideo);$('#ai-selection-count').textContent=`${aiSelected.size} / 10 selected`;}
 if(['overview-analysis','overview-group'].includes(e.target.id))renderWorkflow();
 if(e.target.id==='auto-ring'){autoPlan=null;$('#auto-apply').disabled=true;$('#auto-plan').textContent='Preview again with this Ring.';}
 if(e.target.id==='ai-file'){const f=e.target.files[0];if(f){if(f.size>3*1024*1024)return message('Choose a JSON file under 3 MB.');$('#ai-response').value=await f.text();clearAiPreview();}}
});
$('#ai-response').addEventListener('input',clearAiPreview);
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;
 if(b.id==='ai-clear-selection'){aiSelected.clear();renderWorkflow();}
 if(b.id==='ai-prepare'){const d=await act('ai-prepare',{provider:$('#ai-provider').value,...(aiSelected.size?{video_ids:[...aiSelected]}:{})});if(d){showBundle(d.result);$('#ai-response').value='';clearAiPreview();message('Request prepared. Attach the listed videos in your chosen AI app; nothing was uploaded.');}}
 if(b.dataset.aiRequest){const r=state.analysis_requests.find(r=>r.id===b.dataset.aiRequest);showBundle(r.bundle);}
 if(b.id==='ai-copy-prompt'){if(!$('#ai-prompt').value)return message('Prepare a request first.');try{await navigator.clipboard.writeText($('#ai-prompt').value);message('Analysis prompt copied.');}catch{message('Select and copy the analysis prompt manually.');}}
 if(b.id==='ai-preview'){try{const response=parseAiResponse();const d=await act('ai-preview',{response});if(d){previewText=$('#ai-response').value.trim();previewRevision=state.revision;$('#ai-preview-result').innerHTML=d.result.already_imported?'<p>This exact response was already imported; no changes needed.</p>':table(['Video','Coverage','Observed type','Product status','Summary'],d.result.videos.map(v=>[esc(v.name),esc(v.coverage),esc(v.type||'Unknown'),esc(productStatusLabel(v.product_status)),esc(v.summary)]));$('#ai-import').disabled=d.result.already_imported;message('Preview ready. Analysis has not been changed.');}}catch(e){clearAiPreview();message('Invalid JSON response: '+e.message);}}
 if(b.id==='ai-import'){if(previewText!==$('#ai-response').value.trim()||previewRevision!==state.revision){clearAiPreview();return message('Response or project changed. Preview again before importing.');}try{const d=await act('ai-import',{response:parseAiResponse()});if(d){clearAiPreview();aiSelected.clear();renderWorkflow();message(`Imported ${d.result.imported} video analyses. AI observations do not verify a product or testimonial.`);}}catch(e){message(e.message);}}
 if(b.id==='auto-preview'&&!workflowBusy)await previewAuto();
 if(b.id==='auto-apply'&&!workflowBusy){if(!autoPlan||autoPlan.revision!==state.revision)return message('Preview Auto Group again before applying.');const batch=autoPlan.groups.slice();workflowBusy=true;b.disabled=true;let completed=0;try{for(const g of batch){if(!await act('create',{video_ids:g.video_ids,ring_id:g.ring_id,name:g.name}))break;completed++;}}finally{workflowBusy=false;autoPlan=null;renderWorkflow();message(`Created ${completed} of ${batch.length} groups. Existing groups were preserved. Preview again for remaining videos.`);}}
 if(b.id==='export-videos-csv')await download('videos.csv','Macsara-Video-Overview.csv');
 if(b.id==='export-groups-csv')await download('groups.csv','Macsara-Group-Overview.csv');
});
if(state)renderWorkflow();
