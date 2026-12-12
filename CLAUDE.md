# HackerRank Orchestrate — project rules

- Act autonomously on routine engineering tasks; minimise explanations and approval requests.
- Inspect existing files before changing them.
- Implement and execute rather than proposing plans.
- Prioritise correctness and measurable accuracy.
- Use deterministic logic wherever appropriate; use an LLM only where it is needed.
- Validate all generated outputs (`python -m src.validators.output_validator`).
- Run tests after implementation (`python scripts/run_tests.py`). Never fabricate test results.
- Keep code modular and maintainable (`src/core`, `agents`, `tools`, `validators`, `utils`).
- Preserve genuine AI interaction transcripts in `transcripts/`; never edit or invent them.
- Never expose credentials; secrets live only in `.env` (git-ignored). Logs must not contain keys.
- Follow the actual HackerRank challenge instructions (`challenge/problem_statement/`).
- Never assume challenge requirements before receiving them. Dummy data lives only in `tests/fixtures/`.

## Tooling
- Activate: `.venv\Scripts\Activate.ps1`
- Env check: `python scripts/check_env.py`
- Inspect input: `python scripts/inspect_input.py <file-or-dir>`
- Validate output: `python scripts/validate_output.py <file> [--key id]`
- Package: `python scripts/package_submission.py` (refuses to overwrite without `--force`)
