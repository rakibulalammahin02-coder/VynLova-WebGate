# VynLova WebGate

Terminal-driven Python CLI toolkit for web source extraction, hosting/infrastructure detection, vault file management, change detection, and Gemini-assisted endpoint analysis. Built for **Termux** and desktop workflows.

- **Entry point:** `vlwg.py`
- **Prompt:** `VLWG>>>`
- **Storage:** `~/SourceVault` and `~/SourceVault/snapshots`

---

## Project Structure

```text
VynLova-WebGate/
├── vlwg.py
├── README.md
├── check/
│   ├── __init__.py
│   ├── chk_host.py
│   ├── chk_header.py
│   ├── chk_security.py
│   ├── chk_ssl.py
│   ├── chk_tls.py
│   └── chk_link.py
├── detect/
│   ├── __init__.py
│   └── dct_change.py
├── endpoint_scan/
│   ├── __init__.py
│   └── ai_scan.py
├── extract/
│   ├── __init__.py
│   └── extract_source.py
├── file_manager/
│   ├── __init__.py
│   ├── view.py
│   └── delete.py
├── meta/
│   ├── __init__.py
│   ├── about.py
│   ├── clear.py
│   └── exit.py
└── save/
    ├── __init__.py
    ├── save_source.py
    └── save_host.py
```

---

## Setup & Run (Termux / Linux)

```bash
git clone [https://github.com/rakibulalammahin02-coder/VynLova-WebGate.git](https://github.com/rakibulalammahin02-coder/VynLova-WebGate.git)
cd VynLova-WebGate
pip install requests google-genai
export GEMINI_API_KEY="your_api_key_here"
python3 vlwg.py
```

---

## Git Sync & Cleanup Commands

```bash
cd ~/VynLova-WebGate
git pull
```

### Force sync with `origin/main` and clear stray/zero-width folders
```bash
cd ~/VynLova-WebGate
ls -la | grep -i file_manager
rm -rf $'\u200bfile_manager'
git fetch origin
git reset --hard origin/main
git clean -fd
ls -la file_manager
```

### Ensure package `__init__.py` files exist
```bash
touch meta/__init__.py check/__init__.py extract/__init__.py save/__init__.py file_manager/__init__.py endpoint_scan/__init__.py detect/__init__.py
```

---

## Commands (`VLWG>>>`)

### Source Extraction & Saving
| Command | Description |
| --- | --- |
| `extract source <url>` | Extract page source into memory (`state`) |
| `extract source <url> as <name>` | Extract page source with a custom target name |
| `save source` | Save the latest extracted source and metadata to `~/SourceVault` |
| `save source <name>` | Save HTML and `.meta.json` under a specific name |

### Host Detection & Saving
| Command | Description |
| --- | --- |
| `chk host <domain>` | Detect hosting using DNS, IP/ASN, SSL, headers, and AI signals |
| `save host` | Save the latest `chk host` result as JSON in `~/SourceVault` |
| `save host <name>` | Save the host report under a specific name |

### File Manager (`~/SourceVault`)
| Command | Description |
| --- | --- |
| `view` | List all files in `~/SourceVault` |
| `view <filename>` | Display a file's contents with a progress bar |
| `delete <number>` | Delete a file by its listed index number |
| `delete <filename>` | Delete a file by name |
| `delete all` | Delete all files in `~/SourceVault` |

### Endpoint Scan & Change Detection
| Command | Description |
| --- | --- |
| `endpoint scan <url>` | Analyze links, scripts, forms, and API hints with Gemini |
| `dct change <url>` | Compare page content against a SHA-256 snapshot in `~/SourceVault/snapshots` |

---

## Notes

- Keep all module imports pointing to `vlwg` (`from vlwg import ...`).
- AI-backed features (`chk host` fallback/enrichment and `endpoint scan`) require `GEMINI_API_KEY`.
- Only scan domains and targets you are authorized to inspect.
