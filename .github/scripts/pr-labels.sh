#!/usr/bin/env bash
# Label and assign a pull request from its title and author.
#
# Inputs (environment): GH_TOKEN, REPO, PR_NUMBER, PR_TITLE, PR_AUTHOR, PR_ASSOCIATION.
# Optional: ALLOW_BAD_TITLE=1 to warn instead of fail on a non-conventional title.
#
# The title is untrusted text (anyone can open a PR). It is only read as a variable,
# never evaluated or printed, and only the regex-checked type and scope are used.
#
# - Maps the Conventional Commits type (feat, fix, docs, ...) to a label.
# - feat(<scope>): ... adds "scope: <scope>". An existing label is reused. A new one is
#   created only for trusted authors (owner, member, collaborator), so outside PRs
#   cannot fill the repository with labels.
# - Assigns the author (skipped for bots).
# - Exits 3 if the title is not a Conventional Commits title. Any other failure (API,
#   permissions) exits non-zero too and is never hidden.
set -euo pipefail

: "${GH_TOKEN:?}" "${REPO:?}" "${PR_NUMBER:?}" "${PR_TITLE:?}" "${PR_AUTHOR:?}" "${PR_ASSOCIATION:?}"

[[ "$PR_NUMBER" =~ ^[0-9]+$ ]] || { echo "::error::Bad PR number"; exit 1; }

case "$PR_ASSOCIATION" in
  OWNER | MEMBER | COLLABORATOR) trusted=1 ;;
  *) trusted=0 ;;
esac

label_exists() {
  local enc
  enc=$(jq -rn --arg s "$1" '$s|@uri')
  gh api "repos/$REPO/labels/$enc" --silent 2>/dev/null
}

add_label() {
  gh api -X POST "repos/$REPO/issues/$PR_NUMBER/labels" -f "labels[]=$1" --silent
  echo "Labelled: $1"
}

re='^([a-z]+)(\(([a-z0-9._/-]{1,30})\))?(!)?: .+'
revert_re='^Revert "'
type="" scope=""
if [[ "$PR_TITLE" =~ $re ]]; then
  type="${BASH_REMATCH[1]}"
  scope="${BASH_REMATCH[3]:-}"
elif [[ "$PR_TITLE" =~ $revert_re ]]; then
  type="revert"   # title made by GitHub's "Revert" button
fi

title_ok=1
case "$type" in
  feat) label="enhancement" ;;
  fix) label="bug" ;;
  docs) label="documentation" ;;
  test) label="tests" ;;
  ci) label="ci" ;;
  build | chore | revert) label="maintenance" ;;
  refactor | style) label="refactor" ;;
  perf) label="performance" ;;
  *) label="" ; title_ok=0 ;;
esac

# Type labels come from labels.yml. Only add one if it exists, so a missing sync
# never makes the API create a label with a random colour.
if [[ -n "$label" ]]; then
  if label_exists "$label"; then add_label "$label"
  else echo "::warning::Label '$label' does not exist yet. Run the 'Sync labels' workflow."; fi
fi

if [[ -n "$scope" && "$scope" != "deps" && "$scope" != "deps-dev" ]]; then
  scope_label="scope: $scope"
  if label_exists "$scope_label"; then
    echo "Reusing existing label '$scope_label'."
    add_label "$scope_label"
  elif [[ "$trusted" == 1 ]]; then
    # Another run may create it at the same moment: accept "already exists".
    if gh api -X POST "repos/$REPO/labels" -f "name=$scope_label" -f color=ededed \
         -f "description=Changes scoped to $scope" --silent 2>/dev/null; then
      echo "Created new label '$scope_label'."
    else
      label_exists "$scope_label" || { echo "::error::Could not create '$scope_label'."; exit 1; }
    fi
    add_label "$scope_label"
  else
    echo "::notice::Scope '$scope' has no label; a maintainer can add it to labels.yml."
  fi
fi

if [[ "$PR_AUTHOR" != *"[bot]" ]]; then
  # The API ignores users who cannot be assigned (e.g. outside contributors).
  gh api -X POST "repos/$REPO/issues/$PR_NUMBER/assignees" -f "assignees[]=$PR_AUTHOR" --silent
fi

if [[ "$title_ok" == 0 ]]; then
  msg="Use a Conventional Commits title, e.g. 'feat(app): add Spanish labels'. Types: feat, fix, docs, test, ci, build, chore, refactor, perf, style, revert."
  if [[ "${ALLOW_BAD_TITLE:-0}" == 1 ]]; then echo "::warning title=PR title::$msg"; exit 0; fi
  echo "::error title=PR title::$msg"
  exit 3
fi
