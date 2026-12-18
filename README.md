# Chat Bridge

Windows desktop Chat-mode conversation archive and cross-account continuation Skill.

Chat Bridge saves Chat-mode metadata and text locally, encrypts private content with Windows DPAPI, imports ChatGPT export files, searches saved conversations, and creates a local continuation chat after an account switch.

## Requirements

- Windows
- Python 3.10 or newer with Tk
- Codex desktop app with `codex_app` thread tools for cloud synchronization

## Install

Download the latest `chat-bridge-skill.zip` from the [Releases page](https://github.com/xingruiyang123/chat-bridge/releases).

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\install.ps1 -Root D:\ChatBridge
```

If Python is not on `PATH`, pass `-Python C:\Path\To\python.exe`.

Run the portable self-test before use.

```powershell
python.exe .\scripts\self_test.py
```

Open the desktop shortcut named `跨账号续聊` after installation. Use a dedicated local folder outside redirected AppData. When upgrading, replace the Skill files and run the installer again with the same archive path and interpreter. This refreshes the shortcut arguments and enables recovery of a stopped watcher. Keep your private folder separate from the Skill.

## Cloud synchronization

Load `references/sync.js` in the current Codex tool context. It reads conversations exposed by the desktop client and stores bounded packets in the private archive. It never reads cookies, browser databases, tokens, or private web endpoints.

Cloud synchronization needs the desktop `codex_app` tools. Local scanning, search, and export import work without those tools.

For hourly sync, ask the desktop agent to create or update a single local automation. This uses model quota. Save the three absolute paths from the installer's `%LOCALAPPDATA%\ChatBridge\runtime.json` in that task. A scheduled process can see a different AppData folder. The following example runs **inside Codex functions.exec**. Replace each example path with the matching installed path.

```js
const runtime = {
  python: "C:\\Python\\python.exe",
  program: "D:\\Skills\\chat-bridge\\scripts\\bridge.py",
  root: "D:\\ChatBridge"
};
const result = await tools.exec_command({
  cmd: "Get-Content -Raw -Encoding UTF8 -LiteralPath 'D:\\Skills\\chat-bridge\\references\\sync.js'",
  max_output_tokens: 10000
});
if (result.exit_code !== 0) throw Error("Cannot load installed sync.js");
const sync = eval(result.output); // Use only the local script you installed and reviewed.
text(await sync(tools, { runtime }));
```

### Check an interrupted run

Run `python.exe .\scripts\bridge.py status --root D:\ChatBridge`. Compare `cloud.at` (Unix seconds) with the task start time. A model disconnect can happen after the archive has already been updated. Model outages or exhausted quota can also prevent a run from starting. Check the next run before creating any additional schedules.

The local watcher records a heartbeat every minute. An hourly sync requests recovery if the enabled watcher has missed three minutes. A manually paused watcher stays paused. Check `watch_state` again after a restart request. The script retries transient desktop reads at most twice per run and leaves writes alone. The `partial` count describes the current read. A skipped conversation may still have media missing from its text archive.

Maintainers can run the optional offline sync tests with `node --test tests/sync.test.cjs` from the repository. Node is not required for normal use.

## Account switching

Cloud conversations remain account-scoped. Chat Bridge preserves selected message text in the encrypted local archive. After switching accounts, it creates a local desktop thread from that context. The user reviews sensitive history before sending it to the active account model.

The original cloud thread, hidden system instructions, memory, attachments, tool state, and cloud permissions do not transfer.

## Security

Keep `D:\ChatBridge\private` private. Do not commit that folder or any ChatGPT export containing personal data. The repository contains no user archive.

## License

MIT
