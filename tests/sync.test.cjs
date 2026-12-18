// Offline fixtures. No desktop account, Windows installation, or real archive needed.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');
const sync = vm.runInNewContext(fs.readFileSync(path.join(__dirname, '..', 'references', 'sync.js'), 'utf8'),
  { setTimeout: fn => fn() });
const runtime = { root: "D:\\Alice's archive", python: "C:\\Python\\python.exe", program: "C:\\Skill\\scripts\\bridge.py" };
const id = '00000000-0000-4000-8000-000000000003';
const row = { id, kind: 'chatgpt', updatedAt: 17, status: 'idle' };
function fixture() {
  let packet;
  const writes = [];
  const tools = {
    async exec_command({cmd}) {
      assert.ok(cmd.includes("root='D:\\Alice''s archive'"));
      assert.ok(cmd.includes('--root $rt.root') && !cmd.includes('LOCALAPPDATA'));
      let value = {queue: runtime.root+'\\private\\queue', local: {errors:[]}, watch:'recent'};
      if (cmd.includes(' receive ')) {
        writes.push(packet.op);
        value = packet.op === 'select' ? [0] : packet.op === 'store' ? {added:1,rows:2,issues:[]} : packet;
      }
      return {exit_code:0,output:JSON.stringify(value)};
    },
    async apply_patch(text) { packet = JSON.parse(text.split('\n')[2].slice(1)); },
    async mcp__codex_app__list_threads({archived}) {return {structuredContent:{threads:archived?[]:[row]}};},
    async mcp__codex_app__list_projects() {return {structuredContent:{projects:[]}};},
    async mcp__codex_app__read_thread() {
      return {structuredContent:{thread:row,turns:[{id:'turn',status:'completed',items:[
        {type:'userMessage',content:[{type:'text',text:'question'}]}, {type:'agentMessage',text:'answer'}
      ]}],page:{order:'newest_first'}}};
    }
  };
  return {tools,writes};
}
test('transient reads retry without repeating writes',async()=>{
  const {tools,writes}=fixture();
  const read=tools.mcp__codex_app__read_thread;
  let calls=0;
  tools.mcp__codex_app__read_thread=async()=>{if(++calls<3)throw Error('stream disconnected');return read();};
  const {report,retries}=await sync(tools,{runtime});
  assert.equal(retries,2);
  assert.equal(report.added,1);
  assert.equal(report.errors,0);
  assert.deepEqual(writes,['select','store','finish']);
});
test('permanent failures never claim success or write an empty revision',async()=>{
  for (const [message,expected] of [['timeout',3],['401 unauthorized',1],['usage limit',1]]) {
    const {tools,writes}=fixture();
    let calls=0;
    tools.mcp__codex_app__read_thread=async()=>{calls++;return {isError:true,content:[{text:message}]};};
    const {report}=await sync(tools,{runtime});
    assert.equal(calls,expected);
    assert.equal(report.errors,1);
    assert.equal(report.read,0);
    assert.deepEqual(writes,['select','finish']);
  }
});
test('a mismatched queue or invalid runtime cannot stage packets',async()=>{
  const {tools,writes}=fixture();
  tools.exec_command=async()=>({exit_code:0,output:JSON.stringify({queue:'C:\\wrong\\private\\queue',local:{errors:[]}})});
  await assert.rejects(sync(tools,{runtime}),/wrong archive/);
  await assert.rejects(sync(tools,{runtime:{...runtime,root:'..\\missing'}}),/runtime path/);
  assert.deepEqual(writes,[]);
});
test('unavailable source is not a successful empty account',async()=>{
  const {tools}=fixture();
  tools.mcp__codex_app__list_threads=async()=>({structuredContent:{threads:[],unavailableSources:['chatgpt']}});
  const {report}=await sync(tools,{runtime});
  assert.equal(report.listed,0);
  assert.ok(report.errors>0);
});
