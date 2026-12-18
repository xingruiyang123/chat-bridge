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

Open the desktop shortcut named `跨账号续聊` after installation.

## Cloud synchronization

Load `references/sync.js` in the current Codex tool context. It reads conversations exposed by the desktop client and stores bounded packets in the private archive. It never reads cookies, browser databases, tokens, or private web endpoints.

Cloud synchronization needs the desktop `codex_app` tools. Local scanning, search, and export import work without those tools.

## Account switching

Cloud conversations remain account-scoped. Chat Bridge preserves selected message text in the encrypted local archive. After switching accounts, it creates a local desktop thread from that context. The user reviews sensitive history before sending it to the active account model.

The original cloud thread, hidden system instructions, memory, attachments, tool state, and cloud permissions do not transfer.

## Security

Keep `D:\ChatBridge\private` private. Do not commit that folder or any ChatGPT export containing personal data. The repository contains no user archive.

## License

MIT
