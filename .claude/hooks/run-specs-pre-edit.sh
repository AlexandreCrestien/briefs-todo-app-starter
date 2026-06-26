#!/usr/bin/env bash
# PreToolUse hook — Edit & Write
# Runs BDD specs relevant to the file being modified.
# Blocks (exit 2) if any spec fails.
set -euo pipefail

input=$(cat)
file_path=$(printf '%s' "$input" | python3 -c \
  "import sys,json; print(json.load(sys.stdin).get('file_path',''))" 2>/dev/null || echo "")

[[ -z "$file_path" ]] && exit 0

ROOT=$(git -C "$(dirname "$file_path")" rev-parse --show-toplevel 2>/dev/null || echo "")
[[ -z "$ROOT" ]] && exit 0

run_python_bdd() {
    local spec_files=("$ROOT/api/tests/test_bdd_login_avatar.py" "$ROOT/api/tests/test_bdd_subtasks.py")
    local found=0
    for f in "${spec_files[@]}"; do [[ -f "$f" ]] && found=1; done
    [[ $found -eq 0 ]] && return 0

    printf '🔍 [SPEC HOOK] Running Python BDD specs before editing %s…\n' "$file_path" >&2
    if ! (cd "$ROOT/api" && uv run pytest tests/test_bdd_login_avatar.py tests/test_bdd_subtasks.py \
          -q --no-cov --tb=short 2>&1); then
        printf '\n🚫 [SPEC HOOK] BDD specs FAILED — fix them before editing this file.\n' >&2
        exit 2
    fi
    printf '✅ [SPEC HOOK] Python BDD specs passed.\n' >&2
}

run_frontend_bdd() {
    local spec_files=("$ROOT/web/tests/steps/login_avatar.test.ts" "$ROOT/web/tests/steps/subtasks.test.ts")
    local found=0
    for f in "${spec_files[@]}"; do [[ -f "$f" ]] && found=1; done
    [[ $found -eq 0 ]] && return 0

    printf '🔍 [SPEC HOOK] Running frontend BDD specs before editing %s…\n' "$file_path" >&2
    if ! (cd "$ROOT/web" && npm run test -- --reporter=verbose \
          "tests/steps/login_avatar.test.ts" "tests/steps/subtasks.test.ts" 2>&1); then
        printf '\n🚫 [SPEC HOOK] Frontend BDD specs FAILED — fix them before editing this file.\n' >&2
        exit 2
    fi
    printf '✅ [SPEC HOOK] Frontend BDD specs passed.\n' >&2
}

case "$file_path" in
    */api/*.py)       run_python_bdd ;;
    */api/tests/*)    run_python_bdd ;;
    */web/src/*)      run_frontend_bdd ;;
    */web/tests/*)    run_frontend_bdd ;;
esac

exit 0
