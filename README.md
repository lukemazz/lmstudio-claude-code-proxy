# LM Studio + Claude Code Proxy

A lightweight proxy that lets you use **Claude Code with a local LM Studio model** instead of the Anthropic API.

It works by translating Anthropic API calls into OpenAI-format requests, which LM Studio's local server understands.

```
Claude Code → proxy (localhost:8000) → LM Studio (localhost:1234)
```

---

## Requirements

- [LM Studio](https://lmstudio.ai/) installed and running with a model loaded
- Python 3
- `flask` and `requests` Python packages (installed automatically by the setup script)

---

## Setup

### macOS / Linux

```bash
chmod +x setup-proxy.sh
./setup-proxy.sh
```

### Windows

> **WSL is required.** LM Studio runs natively on Windows, but the proxy and Claude Code run inside WSL.

1. If you don't have WSL, open **PowerShell as Administrator** and run:
   ```powershell
   wsl --install
   ```
   Then restart your computer.

2. Double-click **`setup.bat`** (or run it from cmd/PowerShell).

   The script will automatically detect your Windows host IP so the proxy inside WSL can reach LM Studio on Windows.

---

## Usage

### macOS / Linux

1. Start LM Studio and load a model (enable the Local Server on port 1234)
2. Run the proxy:
   ```bash
   ./start-proxy.sh
   ```
3. In a new terminal, reload your shell and use Claude Code:
   ```bash
   source ~/.zshrc   # or ~/.bashrc
   claude "hello"
   ```

### Windows

1. Start LM Studio on Windows and load a model (enable the Local Server on port 1234)
2. Double-click **`start-proxy.bat`** (or run it from cmd/PowerShell)
3. Open a WSL terminal, reload your shell, and use Claude Code:
   ```bash
   source ~/.bashrc
   claude "hello"
   ```

---

## How it works

| Component | Description |
|-----------|-------------|
| `anthropic-to-openai-proxy.py` | Flask server that translates Anthropic API → OpenAI API format |
| `setup-proxy.sh` | One-time setup: installs deps, configures shell env vars |
| `start-proxy.sh` | Starts the proxy server (run this every session) |
| `setup.bat` | Windows launcher for `setup-proxy.sh` via WSL |
| `start-proxy.bat` | Windows launcher for `start-proxy.sh` via WSL |

### Environment variables set by setup

| Variable | Value | Description |
|----------|-------|-------------|
| `ANTHROPIC_BASE_URL` | `http://localhost:8000` | Points Claude Code to the proxy |
| `ANTHROPIC_API_KEY` | `lm-studio` | Dummy key (LM Studio doesn't need a real one) |
| `LMSTUDIO_URL` | `http://<windows-host-ip>:1234/v1` | WSL only: Windows host IP for LM Studio |

### Overriding configuration via env vars

```bash
# Use a different LM Studio port or host
export LMSTUDIO_URL="http://192.168.1.10:1234/v1"

# Use a different model at runtime
export LMSTUDIO_MODEL="my-other-model"
```

---

## Troubleshooting

**`Connection refused` on proxy start**
- Make sure LM Studio's Local Server is running (green indicator in LM Studio)

**WSL can't reach LM Studio on Windows**
- In LM Studio, go to Settings → Local Server and make sure it's bound to `0.0.0.0` (not just `127.0.0.1`)
- Check your Windows Firewall isn't blocking port 1234

**Model name mismatch**
- Open LM Studio → Local Server tab → copy the exact model identifier shown there
- Re-run `setup-proxy.sh` or set: `export LMSTUDIO_MODEL="your-model-name"`
