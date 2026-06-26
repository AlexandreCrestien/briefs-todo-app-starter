#!/usr/bin/env bash
# PreToolUse hook — Write
# Blocks writing to .env files and detects common secret patterns in file content.
set -euo pipefail

input=$(cat)

file_path=$(printf '%s' "$input" | python3 -c "import sys,json; print(json.load(sys.stdin).get('file_path',''))" 2>/dev/null || echo "")
content=$(printf '%s' "$input" | python3 -c "import sys,json; print(json.load(sys.stdin).get('content',''))" 2>/dev/null || echo "")

# Block writing to .env files (allow .env.example)
if printf '%s' "$file_path" | grep -qE '\.env$|\.env\.local$|\.env\.production$'; then
    printf '\n🔒 [SECURITY HOOK] Blocked: writing to "%s".\n' "$file_path" >&2
    printf '   .env files must be managed manually, never written by the AI.\n' >&2
    printf '   Document variable names in .env.example instead.\n' >&2
    exit 2
fi

# Detect common hardcoded secret patterns in content
secret_patterns=(
    "[Pp][Aa][Ss][Ss][Ww][Oo][Rr][Dd]\s*=\s*[\"'][^\"' ]{6,}"
    "[Ss][Ee][Cc][Rr][Ee][Tt]\s*=\s*[\"'][A-Za-z0-9+/=_-]{12,}"
    "[Aa][Pp][Ii][_-]?[Kk][Ee][Yy]\s*=\s*[\"'][A-Za-z0-9._-]{16,}"
    "[Aa][Cc][Cc][Ee][Ss][Ss][_-]?[Tt][Oo][Kk][Ee][Nn]\s*=\s*[\"'][A-Za-z0-9._-]{16,}"
    'sk-[A-Za-z0-9._-]{20,}'
    'ghp_[A-Za-z0-9]{30,}'
    'AKIA[A-Z0-9]{16}'
)

for pattern in "${secret_patterns[@]}"; do
    if printf '%s' "$content" | grep -qE "$pattern" 2>/dev/null; then
        printf '\n⚠️  [SECURITY HOOK] Potential hardcoded secret in "%s".\n' "$file_path" >&2
        printf '   Move credentials to .env and reference them via environment variables.\n' >&2
        exit 2
    fi
done

exit 0
