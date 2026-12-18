"""Small local archive browser. It never sends a message by itself."""
from __future__ import annotations
import json, os, subprocess, sys, tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import quote

BASE=Path(os.environ['LOCALAPPDATA'])/'ChatBridge'
RUNTIME=BASE/'runtime.json'
def runtime():
    if not RUNTIME.is_file(): raise RuntimeError('Run install.ps1 first')
    return json.loads(RUNTIME.read_text(encoding='utf-8-sig'))
def call(*args):
    r=runtime(); env=os.environ.copy()
    p=subprocess.run([r['python'],'-B','-X','utf8',r['program'],*args],capture_output=True,text=True,encoding='utf-8',env=env,timeout=45)
    if p.returncode: raise RuntimeError((p.stderr or p.stdout or 'operation failed').strip()[-500:])
    return json.loads(p.stdout)
def open_desktop(url):
    if not url.startswith('codex://'): raise ValueError('Invalid desktop URL')
    os.startfile(url)
def draft(k,revision=None):
    # Existing CLI entrypoint. Keep it for scripts and keyboard launchers.
    root=tk.Tk(); root.withdraw()
    try:
        text=call('context',k,*(([ '--revision',str(revision)] if revision else [])),'--limit','6000')
        root.clipboard_clear(); root.clipboard_append(text); root.update()
        messagebox.showinfo('跨账号续聊','续聊提示已复制。打开桌面 Chat 后粘贴并发送。',parent=root)
    finally: root.destroy()
class App:
    def __init__(self,root):
        self.root=root;root.title('跨账号续聊');root.geometry('930x590');root.minsize(720,420)
        self.search=tk.StringVar();self.status=tk.StringVar(value='准备就绪')
        top=ttk.Frame(root,padding=10);top.pack(fill='x')
        ttk.Label(top,text='搜索旧聊天').pack(side='left')
        entry=ttk.Entry(top,textvariable=self.search);entry.pack(side='left',fill='x',expand=True,padx=8);entry.bind('<Return>',lambda e:self.refresh())
        ttk.Button(top,text='搜索',command=self.refresh).pack(side='left')
        columns=('title','state','date','versions')
        self.tree=ttk.Treeview(root,columns=columns,show='headings',selectmode='browse')
        for c,t,w in [('title','话题',360),('state','本地状态',150),('date','最近更新',170),('versions','版本',80)]:self.tree.heading(c,text=t);self.tree.column(c,width=w,anchor='w')
        self.tree.pack(fill='both',expand=True,padx=10);self.tree.bind('<Double-1>',lambda e:self.continue_chat())
        bottom=ttk.Frame(root,padding=10);bottom.pack(fill='x')
        for text,fn in [('刷新',self.refresh),('打开原云端聊天',self.open_source),('复制续聊提示',self.copy_context),('打开桌面续聊',self.continue_chat),('导入导出包',self.import_file)]:ttk.Button(bottom,text=text,command=fn).pack(side='left',padx=(0,7))
        ttk.Label(bottom,textvariable=self.status).pack(side='right')
        self.refresh()
    def selected(self):
        sel=self.tree.selection()
        if not sel: raise RuntimeError('先选择一条聊天')
        return sel[0]
    def run(self,fn):
        try: return fn()
        except Exception as e: messagebox.showerror('跨账号续聊',str(e),parent=self.root)
    def refresh(self):
        def go():
            rows=call('search',self.search.get(),'--limit','300')
            for i in self.tree.get_children():self.tree.delete(i)
            for row in rows:self.tree.insert('', 'end', iid=row['key'], values=(row['title'],row['state'],row['date'],row['versions']))
            self.status.set(f'找到 {len(rows)} 条')
        self.run(go)
    def copy_context(self):
        def go():
            k=self.selected();text=call('context',k,'--limit','28000');self.root.clipboard_clear();self.root.clipboard_append(text);self.root.update();self.status.set('已复制完整续聊提示')
        self.run(go)
    def open_source(self):
        def go():
            cid=call('source',self.selected())['conversationId'];open_desktop('codex://threads/'+cid);self.status.set('已请求打开原云端聊天')
        self.run(go)
    def continue_chat(self):
        def go():
            text=call('context',self.selected(),'--limit','6000')
            url='codex://new?prompt='+quote(text,safe='')
            if len(url)>28000:raise RuntimeError('历史内容过长。先点“复制续聊提示”，再粘贴到新聊天。')
            open_desktop(url);self.status.set('已打开桌面新聊天，检查内容后发送')
        self.run(go)
    def import_file(self):
        def go():
            f=filedialog.askopenfilename(parent=self.root,filetypes=[('ChatGPT 导出','*.zip *.json'),('所有文件','*.*')])
            if not f:return
            result=call('import',f);self.refresh();self.status.set(f"导入 {result.get('added',0)} 个版本")
        self.run(go)
def launch():
    root=tk.Tk();App(root);root.mainloop()
