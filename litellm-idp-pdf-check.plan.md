---
name: litellm-idp-pdf-check
overview: Create a small Python proof-of-concept that uses the LiteLLM Python SDK with Gemini to perform document-to-text extraction from `test-1.pdf` and verify it agrees with `test-1.txt`, using `GEMINI_API_KEY` from the environment.
todos:
  - id: create-script
    content: Create standalone LiteLLM+Gemini IDP verification script for PDF vs expected text
    status: pending
  - id: define-json-schema
    content: Define JSON schema for transcription output including confidence
    status: pending
  - id: add-dependency
    content: Add minimal Python dependency file with litellm
    status: pending
  - id: document-run-steps
    content: Add concise usage instructions
    status: pending
  - id: run-validation
    content: Execute script and verify PASS/FAIL behavior
    status: pending
isProject: false
---

# LiteLLM SDK IDP Script Plan

## Scope

Build a minimal local test harness (no proxy server) that:

- Sends `[/home/byron/p/dev-explore/ai-explore/litellm-explore/test-1.pdf](/home/byron/p/dev-explore/ai-explore/litellm-explore/test-1.pdf)` to Gemini through LiteLLM Python SDK.
- Extracts plain text from the document (IDP-style OCR/extraction via model).
- Produces structured JSON output with transcription and confidence metadata.
- Compares model output with expected text from `[/home/byron/p/dev-explore/ai-explore/litellm-explore/test-1.txt](/home/byron/p/dev-explore/ai-explore/litellm-explore/test-1.txt)`.
- Fails with clear diagnostics when they do not agree.

## Planned Files

- Add `[/home/byron/p/dev-explore/ai-explore/litellm-explore/idp-gemini-test.py](/home/byron/p/dev-explore/ai-explore/litellm-explore/idp-gemini-test.py)`
  - Standalone script entry point.
  - Reads `GEMINI_API_KEY` from environment and exits with actionable error if missing.
  - Reads PDF bytes, sends multimodal request to LiteLLM (`model='gemini/gemini-2.5-flash'` by default, configurable via CLI/env).
  - Prompts model to return JSON matching a strict schema.
  - Validates response JSON against schema before comparison.
  - Loads expected text from `test-1.txt`.
  - Compares `transcription` field using normalization (trim, collapse whitespace, normalize line endings) to avoid false negatives from formatting differences.
  - Prints PASS/FAIL summary, plus expected vs actual excerpts on mismatch.
- Add `[/home/byron/p/dev-explore/ai-explore/litellm-explore/transcription.schema.json](/home/byron/p/dev-explore/ai-explore/litellm-explore/transcription.schema.json)`
  - JSON Schema (Draft 2020-12) for LLM response output.
  - Required fields:
    - `transcription` (string)
    - `confidence_score` (number, range 0.0 to 1.0)
    - `confidence_label` (enum: `low`, `medium`, `high`)
    - `model` (string): model identifier used, e.g. `gemini/gemini-2.5-flash`.
  - Optional fields:
    - `configuration` (string): human-readable run settings, e.g. `temperature=0.2, top_p=0.95`.
    - `notes` (string)
  - `additionalProperties: false` to keep output strict and testable.
- Add `[/home/byron/p/dev-explore/ai-explore/litellm-explore/requirements.txt](/home/byron/p/dev-explore/ai-explore/litellm-explore/requirements.txt)`
  - Include `litellm` dependency only (keep minimal).
- Optionally add `[/home/byron/p/dev-explore/ai-explore/litellm-explore/README.md](/home/byron/p/dev-explore/ai-explore/litellm-explore/README.md)`
  - Quick run instructions:
    - `python -m venv .venv && source .venv/bin/activate`
    - `pip install -r requirements.txt`
    - `export GEMINI_API_KEY=...`
    - `python idp-gemini-test.py`

## Verification Strategy

- Run script end-to-end with current sample files.
- Confirm model output parses as JSON and passes schema validation.
- Confirm non-zero exit code on mismatch and zero exit code on match.
- Confirm error handling for missing `GEMINI_API_KEY`.

## Defaults

- Use `gemini/gemini-2.5-flash` as default model for speed/cost.
- Use normalized exact-match as agreement rule (deterministic and easy to reason about).

