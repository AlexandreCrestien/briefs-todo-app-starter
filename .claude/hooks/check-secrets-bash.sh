#!/usr/bin/env bash
# PreToolUse hook — Bash
# Blocks git operations that would expose .env files with real credentials.
set -euo pipefail

input=$(cat)
cmd=$(printf '%s' "$input" | python3 -c "import sys,json; print(json.load(sys.stdin).get('command',''))" 2>/dev/null || echo "")

# Block: git add targeting any .env* file except .env.example
if printf '%s' "$cmd" | grep -qE 'git\s+add\s+.*\.env'; then
    if ! printf '%s' "$cmd" | grep -qE 'git\s+add\s+.*\.env\.example'; then
        printf '\n🔒 [SECURITY HOOK] Blocked: "git add" on a .env file.\n' >&2
        printf '   .env files must never be staged. Use .env.example for documentation.\n' >&2
        exit 2
    fi
fi

# Block: rm on .gitignore (could expose previously ignored secrets)
if printf '%s' "$cmd" | grep -qE 'rm\s.*\.gitignore'; then
    printf '\n🔒 [SECURITY HOOK] Blocked: deleting .gitignore risks exposing secret files.\n' >&2
    exit 2
fi

exit 0
