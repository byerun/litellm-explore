#!/usr/bin/env python3
"""
IDP test: extract text from a PDF via LiteLLM (Gemini) and verify against expected text.
Learning/exploration code; inline comments describe how LiteLLM is used (API, message format,
and response handling). Uses GEMINI_API_KEY from the environment.
Output must conform to transcription.schema.json.
"""

import argparse
import base64
import json
import os
import re
import sys
from pathlib import Path

import jsonschema
# LiteLLM provides a single completion() API that routes to many providers (OpenAI, Gemini,
# Anthropic, etc.). It uses the provider/model naming convention and reads API keys from
# env vars (e.g. GEMINI_API_KEY for Gemini). See https://docs.litellm.ai/docs/
from litellm import completion

# Paths relative to script directory
SCRIPT_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = SCRIPT_DIR / 'transcription.schema.json'
DEFAULT_PDF = SCRIPT_DIR / 'test-1.pdf'
DEFAULT_EXPECTED = SCRIPT_DIR / 'test-1.txt'
# LiteLLM model string: "provider/model-name". For Gemini, "gemini/gemini-2.5-flash" etc.
# LiteLLM infers the provider from this prefix and calls the right API.
DEFAULT_MODEL = 'gemini/gemini-2.5-flash'

IDP_PROMPT = '''Extract all text from this document exactly as it appears (transcription). Do not add or rephrase.
Respond with a JSON object that has exactly these keys:
- "transcription": the full extracted text as a single string.
- "confidence_score": a number between 0.0 and 1.0 for how confident you are in the transcription.
- "confidence_label": one of "low", "medium", or "high".
- "notes": optional brief note (e.g. any uncertainty or observation); include it when helpful.
Return only valid JSON, no markdown or extra text.'''


def load_schema():
    with open(SCHEMA_PATH, encoding='utf-8') as f:
        return json.load(f)


def normalize_text(s):
    s = s.strip()
    s = re.sub(r'\s+', ' ', s)
    return s


def infer_test_name(pdf_path: Path, expected_path: Path) -> str:
    # Prefer the expected text's filename stem (e.g. 'test-2' from 'test-2.txt'),
    # so the output JSON name stays aligned with the golden text.
    if expected_path.stem:
        return expected_path.stem
    if pdf_path.stem:
        return pdf_path.stem
    return 'test'


def main():
    parser = argparse.ArgumentParser(description='IDP: PDF to text via Gemini, verify against expected file.')
    parser.add_argument('--pdf', type=Path, default=DEFAULT_PDF, help='Input PDF path')
    parser.add_argument('--expected', type=Path, default=DEFAULT_EXPECTED, help='Expected text file path')
    parser.add_argument('--model', type=str, default=os.environ.get('IDP_MODEL', DEFAULT_MODEL), help='LiteLLM model')
    parser.add_argument('--temperature', type=float, default=0.0, help='Sampling temperature')
    parser.add_argument(
        '--out-json',
        type=Path,
        default=None,
        help='Write validated transcription JSON to this file',
    )
    parser.add_argument(
        '--fill-missing-notes',
        action='store_true',
        help='If the model omits notes, set notes to a deterministic value (for exercising the field)',
    )
    args = parser.parse_args()
    if args.out_json is None:
        test_name = infer_test_name(args.pdf, args.expected)
        args.out_json = SCRIPT_DIR / f'idp-{test_name}-response.json'

    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        print('Error: GEMINI_API_KEY environment variable is not set.', file=sys.stderr)
        sys.exit(2)

    if not args.pdf.exists():
        print(f'Error: PDF not found: {args.pdf}', file=sys.stderr)
        sys.exit(2)
    if not args.expected.exists():
        print(f'Error: Expected file not found: {args.expected}', file=sys.stderr)
        sys.exit(2)

    # LiteLLM accepts inline binary content via data URLs. We encode the PDF as base64 and
    # use the standard data URL form so the provider (Gemini) receives the file inline.
    pdf_bytes = args.pdf.read_bytes()
    encoded = base64.b64encode(pdf_bytes).decode('utf-8')
    base64_url = f'data:application/pdf;base64,{encoded}'

    # LiteLLM uses OpenAI-style messages: each message has 'role' and 'content'.
    # For multimodal inputs, 'content' can be a list of parts. Supported part types include
    # {'type': 'text', 'text': '...'} and {'type': 'file', 'file': {...}}. LiteLLM translates
    # this into the format expected by each provider (e.g. Gemini's inline data + parts).
    file_content = [
        {'type': 'text', 'text': IDP_PROMPT},
        # 'detail': 'high' tells LiteLLM to request higher media resolution for
        # this Gemini file part (maps to Gemini's MEDIA_RESOLUTION_HIGH),
        # increasing token usage/cost vs 'detail': 'low'.
        {'type': 'file', 'file': {'file_data': base64_url, 'detail': 'high'}},
    ]

    # completion() is the main entry point. It returns an OpenAI-shaped response object
    # (response.choices[0].message.content). LiteLLM handles auth via env (GEMINI_API_KEY).
    try:
        response = completion(
            model=args.model,
            messages=[{'role': 'user', 'content': file_content}],
            temperature=args.temperature,
        )
    except Exception as e:
        print(f'LiteLLM request failed: {e}', file=sys.stderr)
        sys.exit(1)

    # Response shape matches OpenAI API: one or more choices, each with message.content (string).
    # Some models wrap JSON in markdown code blocks; strip those for parsing.
    content = response.choices[0].message.content
    content = content.strip()
    if content.startswith('```'):
        content = re.sub(r'^```\w*\n?', '', content)
        content = re.sub(r'\n?```\s*$', '', content)
    raw = json.loads(content)

    # Inject model and configuration so response matches schema
    config_parts = [f'temperature={args.temperature}', 'media_resolution=high']
    payload = {
        'transcription': raw.get('transcription', ''),
        'confidence_score': raw.get('confidence_score', 0.0),
        'confidence_label': raw.get('confidence_label', 'medium'),
        'model': args.model,
        'configuration': ', '.join(config_parts),
    }
    if 'notes' in raw and raw['notes'] and str(raw['notes']).strip():
        payload['notes'] = raw['notes'].strip() if isinstance(raw['notes'], str) else raw['notes']
    else:
        if args.fill_missing_notes:
            payload['notes'] = (
                f'Auto-filled (confidence: {payload["confidence_label"]}, '
                f'score: {payload["confidence_score"]})'
            )
        else:
            print(
                'Warning: model response omitted or left empty the optional "notes" field.',
                file=sys.stderr,
            )

    schema = load_schema()
    try:
        jsonschema.validate(instance=payload, schema=schema)
    except jsonschema.ValidationError as e:
        print(f'Schema validation failed: {e}', file=sys.stderr)
        sys.exit(1)

    try:
        args.out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
    except OSError as e:
        print(f'Warning: failed to write JSON output to {args.out_json}: {e}', file=sys.stderr)

    expected_text = args.expected.read_text(encoding='utf-8')
    expected_norm = normalize_text(expected_text)
    actual_norm = normalize_text(payload['transcription'])

    if expected_norm == actual_norm:
        print('PASS: Transcription agrees with expected text.')
        print(f'  Confidence: {payload["confidence_label"]} ({payload["confidence_score"]})')
        sys.exit(0)
    else:
        print('FAIL: Transcription does not agree with expected text.')
        print('  Expected (normalized):', repr(expected_norm[:200]))
        print('  Actual (normalized):  ', repr(actual_norm[:200]))
        sys.exit(1)


if __name__ == '__main__':
    main()
