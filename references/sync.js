// Run inside Codex functions.exec. Only the four named, desktop-provided tools touch data.
(async function sync(tools,options={}) {
  const counts={listed:0,unchanged:0,read:0,added:0,messages:0,partial:0,errors:0,pending:0};
  const diagnostics={};
  const error=(where)=>{counts.errors++;diagnostics[where]=(diagnostics[where]||0)+1;};
  async function local(action) {
    if(!/^(prepare|receive packet-\d+-\d+\.json)$/.test(action))throw Error("action");
    const r=await tools.exec_command({cmd:"$ErrorActionPreference='Stop'; $rt=Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $env:LOCALAPPDATA 'ChatBridge\\runtime.json') | ConvertFrom-Json; & $rt.python -B -X utf8 $rt.program "+action,max_output_tokens:3000});
    let out=r.output, code=r.exit_code, sid=r.session_id;
    while(sid){const more=await tools.write_stdin({session_id:sid,chars:"",yield_time_ms:15000});out+=more.output;code=more.exit_code;sid=more.session_id;}
    if(code!==0)throw Error("local operation failed");
    return JSON.parse(out);
  }
  const {queue,local:scan}=await local("prepare");
  if(!/^[A-Za-z]:\\[^\r\n]+\\private\\queue$/.test(queue))throw Error("private directory");
  const run=Date.now().toString()+String(Math.floor(Math.random()*1e7));
  let sequence=0;
  async function packet(data) {
    const name="packet-"+run+"-"+(++sequence)+".json";
    const line=JSON.stringify(data).replace(/[\u0085\u2028\u2029]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0"));
    if(line.length>15000000)throw Error("packet size");
    const filename=queue.replaceAll("\\","/")+"/"+name;
    const res=await tools.apply_patch("*** Begin Patch\n*** Add File: "+filename+"\n+"+line+"\n*** End Patch");
    if(res?.isError)throw Error("staging");
    return local("receive "+name);
  }
  async function call(f,args) {
    const r=await f(args);if(r.isError)throw Error("desktop");
    return r.structuredContent??JSON.parse(r.content[0].text);
  }
  const entries=new Map();
  async function list(scope) {
    let cursor;const seen=new Set();
    for(let page=0;page<500;page++){
      const data=await call(tools.mcp__codex_app__list_threads,{mode:"history",source:"chatgpt",limit:50,...scope,...(cursor?{cursor}:{})});
      if(!Array.isArray(data.threads))throw Error("list format");
      for(const t of data.threads){
        if(t.kind!=="chatgpt"||t.isWork===true)continue;
        if(!/^[a-f0-9-]{36}$/i.test(t.id)||!t.updatedAt){error('metadata');continue;}
        const idle=(t.status?.type??t.status);
        if(idle&&['running','inProgress','streaming','pending'].includes(idle)){counts.pending++;continue;}
        entries.set(t.id,{id:t.id,stamp:String(t.updatedAt)});
      }
      cursor=data.nextCursor;
      if(!cursor)return;
      if(seen.has(cursor))throw Error('cursor');
      seen.add(cursor);
    }
    throw Error('page count');
  }
  for(const scope of [{},{archived:true}]){
    try{await list(scope);}catch{error(scope.archived?'archive':'history');}
  }
  try{
    const all=await call(tools.mcp__codex_app__list_projects,{});
    for(const p of all.projects){
      if(!/chatgpt/i.test(p.projectKind)||p.isShared||p.shared||!p.projectId)continue;
      try{await list({projectId:p.projectId});}catch{error('project');}
    }
  }catch{error('project-list');}
  counts.listed=entries.size;
  async function capture(row) {
    const flags=new Set(),ids=new Set(),turns=[],pages=new Set();
    let cursor,header;
    for(let i=0;i<500;i++){
      const result=await call(tools.mcp__codex_app__read_thread,{
        threadId:row.id,includeTurns:true,turnLimit:10,itemLimit:100,maxOutputCharsPerItem:20000,...(cursor?{cursor}:{})
      });
      if(result.thread?.id!==row.id||result.thread.kind!=="chatgpt"||result.thread.isWork||!Array.isArray(result.turns))throw Error('source');
      if(header && result.thread.updatedAt!==header.updatedAt)throw Error('changed during read');
      header=result.thread;
      if(result.attachments?.length)flags.add('media');
      const chunk=[];
      for(const turn of result.turns) {
        if(!turn.id || ids.has(turn.id)){flags.add("page");continue;}
        ids.add(turn.id);
        if(turn.nextItemCursor||turn.hasMoreItems||turn.itemPage?.hasMore||turn.itemsPage?.hasMore||turn.items?.length>=100)flags.add("page");
        const items=(turn.items||[]).map(item=>{
          if(item.type==="userMessage")return {type:item.type,content:(item.content||[]).map(p=>p.type==='text'?{type:'text',text:p.text}:{type:'other'}),truncated:item.truncated||item.isTruncated||item.content?.some(p=>p.truncated||p.isTruncated)};
          if(item.type==="agentMessage")return {type:item.type,text:item.text,truncated:item.truncated||item.isTruncated||item.textTruncated};
          return {type:item.type};
        });
        chunk.push({status:turn.status,items});
      }
      if(result.page?.order==="newest_first")chunk.reverse();
      else if(!['oldest_first','chronological'].includes(result.page?.order)&&chunk.length>1)flags.add('page');
      if(result.page?.order==="newest_first")turns.unshift(...chunk);else turns.push(...chunk);
      cursor=result.page?.nextCursor??result.nextCursor;
      if(!cursor) {
        if(result.page?.hasMore)flags.add('page');
        break;
      }
      if(pages.has(cursor)||i===499){flags.add("page");break;}
      pages.add(cursor);
    }
    if(!turns.length||!header)throw Error('empty');
    const thread={id:row.id,kind:"chatgpt",title:header.title,updatedAt:header.updatedAt||Number(row.stamp)};
    return packet({op:"store",stamp:row.stamp,thread,turns,issues:[...flags]});
  }
  const all=[...entries.values()],todo=[];
  for(let i=0;i<all.length;i+=200){
    const group=all.slice(i,i+200);
    const need=options.force?group.map((_,j)=>j):await packet({op:'select',entries:group});
    counts.unchanged+=group.length-need.length;
    todo.push(...need.map(j=>group[j]));
  }
  const max=options.max??60;
  counts.pending+=Math.max(0,todo.length-max);
  for(const row of todo.slice(0,max)){
    try{
      const v=await capture(row);
      counts.read++;counts.added+=v.added;counts.messages+=v.rows;
      if(v.issues.length)counts.partial++;
    }catch{error('read-or-store');}
  }
  const report=await packet({op:'finish',...counts});
  return {report,diagnostics,local:scan};
})
