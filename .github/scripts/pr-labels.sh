#!/usr/bin/env bash
# Label and assign a pull request from its title and author.
#
# Inputs (environment): GH_TOKEN, REPO, PR_NUMBER, PR_TITLE, PR_AUTHOR.
# The title is untrusted text: it is only ever read as a variable, never run.
#
# - Maps the Conventional Commits type (feat, fix, docs, ...) to an existing label.
# - Reuses an existing "scope: <name>" label for feat(<name>): ..., and creates it
#   only if it does not exist yet.
# - Assigns the author (skipped for bots).
# - Fails if the title is not a Conventional Commits title, so the changelog stays usable.
set -euo pipefail

: "${GH_TOKEN:?}" "${REPO:?}" "${PR_NUMBER:?}" "${PR_TITLE:?}" "${PR_AUTHOR:?}"

re='^([a-z]+)(\(([a-z0-9._/-]{1,30})\))?(!)?: .+'
if [[ ! "$PR_TITLE" =~ $re ]]; then
  echo "::error title=PR title::Use a Conventional Commits title, e.g. 'feat(app): add Spanish labels'. Types: feat, fix, docs, test, ci, build, chore, refactor, perf, style, revert."
  bad_title=1
else
  bad_title=0
  type="${BASH_REMATCH[1]}"
  scope="${BASH_REMATCH[3]:-}"

  case "$type" in
    feat) label="enhancement" ;;
    fix) label="bug" ;;
    docs) label="documentation" ;;
    test) label="tests" ;;
    ci) label="ci" ;;
    build | chore | revert) label="maintenance" ;;
    refactor | style) label="refactor" ;;
    perf) label="performance" ;;
    *) label="" ; echo "::warning::Unknown type '$type': no type label added." ;;
  esac

  labels=()
  [[ -n "$label" ]] && labels+=("$label")

  # Scope label: reuse it if it exists, create it only when it is new.
  if [[ -n "$scope" && "$scope" != "deps" && "$scope" != "deps-dev" ]]; then
    scope_label="scope: $scope"
    if gh label list --repo "$REPO" --limit 200 --json name --jq '.[].name' | grep -Fxq "$scope_label"; then
      echo "Reusing existing label '$scope_label'."
    else
      gh label create "$scope_label" --repo "$REPO" --color ededed \
        --description "Changes scoped to $scope" >/dev/null
      echo "Created new label '$scope_label'."
    fi
    labels+=("$scope_label")
  fi

  for l in "${labels[@]}"; do
    gh pr edit "$PR_NUMBER" --repo "$REPO" --add-label "$l" >/dev/null
    echo "Labelled: $l"
  done
fi

if [[ "$PR_AUTHOR" != *"[bot]" ]]; then
  gh pr edit "$PR_NUMBER" --repo "$REPO" --add-assignee "$PR_AUTHOR" >/dev/null || echo "::warning::Could not assign $PR_AUTHOR."
fi

exit "$bad_title"
