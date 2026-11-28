#!/usr/bin/env bash
# The only write access the issue-triage agent has. It acts on exactly one issue
# (TRIAGE_ISSUE, set by the workflow), applies only allowlisted labels, and posts at
# most one comment per run. `claude:fix` is deliberately NOT allowlisted: only a
# maintainer can hand an issue to the fix agent.
#
#   scripts/triage.sh label add <label>...
#   scripts/triage.sh label remove <label>...
#   scripts/triage.sh comment <text>
set -euo pipefail

: "${TRIAGE_ISSUE:?TRIAGE_ISSUE must be set by the workflow}"
: "${GITHUB_REPOSITORY:?GITHUB_REPOSITORY must be set}"
[[ "$TRIAGE_ISSUE" =~ ^[0-9]+$ ]] || { echo "bad issue number" >&2; exit 2; }

ALLOWED_LABELS=(bug model-report enhancement question needs-info needs-hardware ready duplicate needs-triage)

allowed() {
  local l
  for l in "${ALLOWED_LABELS[@]}"; do [[ "$1" == "$l" ]] && return 0; done
  return 1
}

case "${1:-}" in
  label)
    op="${2:-}"; shift 2 || true
    [[ "$op" == add || "$op" == remove ]] || { echo "usage: label add|remove <label>..." >&2; exit 2; }
    (( $# > 0 )) || { echo "no labels given" >&2; exit 2; }
    for l in "$@"; do allowed "$l" || { echo "label not allowed: $l" >&2; exit 2; }; done
    joined=$(IFS=,; echo "$*")
    gh issue edit "$TRIAGE_ISSUE" --repo "$GITHUB_REPOSITORY" "--$op-label" "$joined"
    ;;
  comment)
    shift
    body="$*"
    [[ -n "$body" ]] || { echo "empty comment" >&2; exit 2; }
    (( ${#body} <= 4000 )) || { echo "comment too long" >&2; exit 2; }
    marker="${RUNNER_TEMP:-/tmp}/triage-commented-$TRIAGE_ISSUE"
    [[ ! -e "$marker" ]] || { echo "already commented in this run" >&2; exit 2; }
    printf '%s\n\n<sub>Automated triage by Claude. A maintainer will review.</sub>\n' "$body" |
      gh issue comment "$TRIAGE_ISSUE" --repo "$GITHUB_REPOSITORY" --body-file -
    touch "$marker"
    ;;
  *)
    echo "usage: $0 label add|remove <label>... | comment <text>" >&2
    exit 2
    ;;
esac
