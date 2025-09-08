> A cleaned-up, more robust **unofficial** client for Locket endpoints (reverse-engineered).
> **FOR TESTING/LEARNING ONLY.** You may violate Locket's Terms by using this; accounts can be banned.

## Features
- PEP8 + type hints
- Central config via **env/.env**
- `requests.Session` with **Retry/backoff** + timeouts
- Structured errors & logging hooks
- CLI (`python -m locket_unofficial ...`) for quick use

## Install
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env with your test credentials & headers