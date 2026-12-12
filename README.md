# orchestrate-hackathon
Provider-independent workspace for HackerRank Orchestrate. See CLAUDE.md for rules and commands.
Status: environment ready; no challenge implemented yet.

## Start a challenge (Windows PowerShell)
1. Put the problem statement in `challenge\problem_statement\` and data in `challenge\input\`.
2. Run from the project root (no activation needed):

```powershell
.\.venv\Scripts\python.exe scripts\start_challenge.py
```

It only reads `challenge\`. With a problem statement present it writes a new
`logs\challenge_context_<timestamp>.md` for Claude Code. Exit code 1 means the environment check failed.
