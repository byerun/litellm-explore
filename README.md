# LiteLLM IDP test

Run the IDP (intelligent document processing) test that transcribes a PDF via Gemini and checks it against expected text.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export GEMINI_API_KEY=your-key-here
```

## Run

```bash
python idp-gemini-test.py
```

Optional: `--pdf`, `--expected`, `--model`, `--temperature`. Exit code 0 on match, 1 on mismatch or API error, 2 on missing env or missing files.
