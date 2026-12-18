"""Portable smoke test. It creates and removes a temporary archive only."""
from __future__ import annotations
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(tempfile.mkdtemp(prefix="chat-bridge-test-"))
try:
    private = ROOT / "private"
    (private / "queue").mkdir(parents=True)
    (private / "导入").mkdir(parents=True)
    (private / "ready").write_text("ChatBridge/1", encoding="utf-8")
    sample = ROOT / "sample.json"
    sample.write_text(json.dumps([{
        "conversation_id": "d1ce55c1-a2d1-4f80-9123-c7dcb4a9c001",
        "title": "Chat Bridge smoke",
        "create_time": 1700000000,
        "current_node": "assistant",
        "mapping": {
            "root": {"id": "root", "parent": None, "message": None},
            "user": {"id": "user", "parent": "root", "message": {
                "author": {"role": "user"}, "recipient": "all",
                "content": {"content_type": "text", "parts": ["smoke question"]}}},
            "assistant": {"id": "assistant", "parent": "user", "message": {
                "author": {"role": "assistant"}, "recipient": "all",
                "content": {"content_type": "text", "parts": ["smoke answer"]}}},
        },
    }], ensure_ascii=False), encoding="utf-8")
    env = os.environ.copy()
    env.pop("CHAT_BRIDGE_HOME",None)
    env["LOCALAPPDATA"] = str(ROOT / "isolated-appdata")
    env["CODEX_HOME"] = str(ROOT / "isolated-codex")
    program = Path(__file__).with_name("bridge.py")
    def run(*args: str) -> dict | list:
        p = subprocess.run([sys.executable, "-B", str(program), *args, "--root", str(ROOT)],
                           env=env, capture_output=True, text=True,
                           encoding="utf-8", check=True)
        return json.loads(p.stdout)
    assert run("import", str(sample))["added"] == 1
    rows = run("search", "smoke")
    assert rows and rows[0]["state"] == "导出文本"
    context = subprocess.run([sys.executable, "-B", str(program), "context", rows[0]["key"], "--root", str(ROOT)],
                             env=env, capture_output=True, text=True,
                             encoding="utf-8", check=True).stdout
    assert "smoke question" in context and "smoke answer" in context
    assert run("status")["with_text"] == 1
    assert run("prepare")["watch"] == "disabled"
    (private / "watch.enabled").touch()
    run("pause")
    assert run("prepare")["watch"] == "paused"
    assert (private / "pause").is_file()
    assert not (private / "watch.lock").exists()
    assert not Path(env["LOCALAPPDATA"]).exists()
    # Exercise the GUI subprocess contract without opening windows or sending text.
    gui_env = {**env, "CHAT_BRIDGE_HOME": str(ROOT)}
    probe = """
from window import call
row=call('search','smoke')[0]
text=call('context',row['key'],'--limit','6000')
assert isinstance(text,str) and 'smoke answer' in text
assert call('source',row['key'])['conversationId'].endswith('c001')
"""
    subprocess.run([sys.executable, "-B", "-X", "utf8", "-c", probe],
                   cwd=program.parent, env=gui_env, check=True)
    # Verify a long conversation's short prefill and full continuation use different limits.
    packet = private / "queue" / "packet-1-1.json"
    payload = {"op":"store","stamp":"1700000001",
               "thread":{"kind":"chatgpt","id":"d1ce55c1-a2d1-4f80-9123-c7dcb4a9c002",
                         "title":"long synthetic chat","updatedAt":1700000001},
               "turns":[{"status":"completed","items":[
                   {"type":"userMessage","content":[{"type":"text","text":"question"}]},
                   {"type":"agentMessage","text":"x"*9000+" last answer"}]}]}
    for expected in (1,0):
        packet.write_text(json.dumps(payload),encoding="utf-8")
        assert run("receive",packet.name)["added"] == expected
        assert not packet.exists()
    k=run("search","long synthetic chat")[0]["key"]
    def get_context(limit):
        return subprocess.check_output([sys.executable,"-B",str(program),"context",k,
                                        "--root",str(ROOT),"--limit",str(limit)],env=env,encoding="utf-8")
    short,full=get_context(6000),get_context(28000)
    assert len(short)<=6000 and len(full)>9000
    assert "last answer" in short and "last answer" in full
    print("chat-bridge self-test passed")
finally:
    shutil.rmtree(ROOT, ignore_errors=True)
