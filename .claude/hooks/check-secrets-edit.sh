#!/usr/bin/env bash
# PreToolUse hook — Edit
# Blocks edits to .env files and detects secret patterns injected via new_string.
set -euo pipefail

input=$(cat)

file_path=$(printf '%s' "$input" | python3 -c "import sys,json; print(json.load(sys.stdin).get('file_path',''))" 2>/dev/null || echo "")
new_string=$(printf '%s' "$input" | python3 -c "import sys,json; print(json.load(sys.stdin).get('new_string',''))" 2>/dev/null || echo "")

# Block editing .env files (allow .env.example)
if printf '%s' "$file_path" | grep -qE '\.env$|\.env\.local$|\.env\.production$'; then
    printf '\n🔒 [SECURITY HOOK] Blocked: editing "%s".\n' "$file_path" >&2
    printf '   .env files must be managed manually, never modified by the AI.\n' >&2
    exit 2
fi

# Detect secrets injected via new_string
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
    if printf '%s' "$new_string" | grep -qE "$pattern" 2>/dev/null; then
        printf '\n⚠️  [SECURITY HOOK] Potential hardcoded secret in edit to "%s".\n' "$file_path" >&2
        printf '   Use environment variables — never hardcode credentials in source files.\n' >&2
        exit 2
    fi
done

exit 0
