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
    env["CHAT_BRIDGE_HOME"] = str(ROOT)
    program = Path(__file__).with_name("bridge.py")
    def run(*args: str) -> dict | list:
        p = subprocess.run([sys.executable, "-B", str(program), *args],
                           env=env, capture_output=True, text=True,
                           encoding="utf-8", check=True)
        return json.loads(p.stdout)
    assert run("import", str(sample))["added"] == 1
    rows = run("search", "smoke")
    assert rows and rows[0]["state"] == "导出文本"
    context = subprocess.run([sys.executable, "-B", str(program), "context", rows[0]["key"]],
                             env=env, capture_output=True, text=True,
                             encoding="utf-8", check=True).stdout
    assert "smoke question" in context and "smoke answer" in context
    assert run("status")["with_text"] == 1
    print("chat-bridge self-test passed")
finally:
    shutil.rmtree(ROOT, ignore_errors=True)
