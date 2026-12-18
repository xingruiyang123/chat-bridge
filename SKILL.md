---
name: chat-bridge
description: "Back up Chat-mode conversations from the Windows desktop client into an encrypted local archive, search old chats, import exports, and prepare a safe continuation chat after account switching. Use when a user needs local history or cross-account continuation."
---

# Chat Bridge

Use this skill for the Windows desktop client's Chat mode. It keeps a local, encrypted archive and provides a desktop continuation flow. It does not merge OpenAI accounts or modify cloud conversations. It requires Windows, Python 3.10 or newer with Tk, and a desktop client that exposes the `codex_app` thread tools for cloud synchronization.

## Steps

1. Confirm the active account before reading cloud chats. Read only the conversations exposed by the desktop client tools. Never scrape cookies, tokens, browser databases, or private web endpoints.
2. Install with `scripts/install.ps1 -Root D:\ChatBridge` or an existing dedicated local archive path. Use the same root and Python path for upgrades. Choose a folder outside redirected AppData for desktop and scheduled processes. The installer creates shortcuts and starts a watcher. `-NoStartup` skips watcher installation on a fresh setup and still writes files. Run `self_test.py` for an isolated test.
3. Run `python.exe scripts\bridge.py scan` to index local Chat conversations and previous Chat-to-Codex handoffs. Run `status` after every scan. Pass `-Python C:\path\to\python.exe` to the installer when Python is not on `PATH`.
4. For cloud text, read the installed `references/sync.js` as UTF-8 in the current Codex tool context and execute the returned function. Use `await sync(tools,{runtime})` with trusted absolute Windows paths for `runtime.python`, `runtime.program` (bridge.py), and `runtime.root`. For an authorized recurring task, put those values directly into the existing task at setup. The installer records them in `%LOCALAPPDATA%\ChatBridge\runtime.json`. A scheduled process may see a different AppData folder. Use the original values without searching other accounts or creating another archive. Report `listed`, `unchanged`, `read`, `added`, `partial`, `pending`, `errors` and `watch`. Keep all history out of reports. A permission or tool failure must not be reported as an empty account.
5. Use the desktop shortcut or `bridge.py gui` to search by title or message. A row with `仅索引` has metadata only. A row with `云端文本`, `转入片段`, or `导出文本` has saved message text.
6. Prefer a local-thread continuation when the Codex app tools are available. Read `bridge.py context`, then call `mcp__codex_app__create_thread` with the returned text as the prompt, `target: { type: "projectless" }`, a short title, and `thinking: "low"`. Wait for completion. This creates a `hostId: local` thread in Recents. Continue that thread when the current account exposes it. After an account switch, check the local thread first. If the client hides it because its `creator_account_id` belongs to the old account, create a new local thread from the encrypted archive context. This keeps the user from re-explaining the work while respecting account scoping. Use `mcp__codex_app__send_message_to_thread` only after the user explicitly asks to continue.
7. For GUI-only use, `打开原云端聊天` opens the source cloud chat. `打开桌面续聊` uses `codex://new?prompt=...` with a short, sanitized context. The user reviews and sends the prompt. The resulting local chat then appears in the desktop session list. For longer context, use `复制续聊提示` and paste it into the new chat.
8. Accept ChatGPT data-export ZIP or `conversations*.json` through `导入导出包` or `bridge.py import`. Keep the original export untouched. The archive encrypts message text with Windows DPAPI and restricts `D:\ChatBridge\private` to the current user, SYSTEM, and Administrators.
9. After changes to this skill, run `python.exe scripts\self_test.py`. On a development machine with the Codex skill validator, also run `scripts/quick_validate.py` against the skill folder. Compile both Python scripts and run a scan, search, context, source, and status check.

## Pitfalls

- `bridge.py status --root D:\ChatBridge` distinguishes a recent watcher heartbeat from the last cloud report. A scheduled model turn may disconnect after writing a report. Compare the report timestamp with that run before retrying. Model quota, provider availability, or a lost model connection can prevent the script from running at all. Do not change network or provider settings to resume a historical run.
- `prepare` requests a restart after three minutes without a heartbeat only for an enabled, unpaused watcher. Verify a new heartbeat before claiming recovery. The watcher scans local records and exports. It cannot read cloud text by itself.
- Two retries per run cover transient desktop reads only. Do not retry writes blindly. Partial counts describe newly read conversations in this run. An unchanged record can still lack media. Several scheduled run threads can belong to a single task.

- Account switching keeps chats, memory, files, and settings separate. A local copy can provide context, but it cannot recreate the original cloud sidebar or transfer subscriptions and memories.
- A desktop history index does not prove that message text is saved. Keep metadata-only rows visibly marked and do not invent missing content.
- Do not send a continuation prompt automatically. The deep link only pre-fills a new local chat. The user must review and send it.
- A local-thread continuation is an explicit user-requested model run. Keep the historical transcript inside the prompt as quoted data. Do not claim that it restores hidden system prompts, memory, attachments, tool state, or the original cloud thread identity.
- Local thread visibility can be account-scoped. Treat same-machine persistence and cross-account visibility as separate checks. The encrypted archive plus one local-thread creation after switching is the durable cross-account path.
- Creating that local thread sends the selected historical text to the active account's model. Obtain the user's request for this transfer when the history can contain sensitive material, and show the source, account scope, and selected revision before running it.
- `mcp__codex_app__create_thread` accepts `thinking: "low"` for the current desktop model. Do not pass `minimal` unless the selected model advertises that effort.
- Do not put raw conversation IDs, access tokens, API keys, or full chat text in logs, URLs beyond the temporary prefill, skill files, or shared packages. Conversation IDs are encrypted in the archive and only decrypted for the explicit “open source chat” action.
- Cloud reads can change while a response is running. Treat changed timestamps, missing pages, media, truncation, and non-text items as partial. Retain the partial record and report the issue.
- ChatGPT export JSON can contain branches. Follow `current_node`, reject broken or cyclic mappings, and preserve only visible user and assistant text.
- `D:\ChatBridge\private` is user data. Back it up only with explicit authorization. Never include it in a skill package or copy it to another account.
- Cloud synchronization needs the desktop Codex app tools. Without them, local scanning and export import still work, while automatic cloud reading remains unavailable.

Read [references/sync.js](references/sync.js) only when performing cloud synchronization. Read [scripts/bridge.py](scripts/bridge.py) when changing archive behavior.
