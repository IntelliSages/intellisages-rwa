#!/usr/bin/env bash
# Make a history-scrubbed copy of the repo for publishing. Your working repo is not touched.
#
#   bash backend/scripts/make_clean_public_copy.sh [source repo] [output folder]
# Defaults: source = current directory, output = ~/intellisages-rwa-public
#
# Every CoinGecko-style key (CG-...) found anywhere in the history is replaced by CG-REDACTED
# in a fresh clone. The script then rescans and refuses to finish if any remain.
# Push the result to a NEW empty public repository, never over the private one.
set -euo pipefail
SRC="$(cd "${1:-.}" && git rev-parse --show-toplevel)"
OUT="${2:-$HOME/intellisages-rwa-public}"
command -v git-filter-repo >/dev/null 2>&1 || python3 -m pip install --quiet --user git-filter-repo || \
  python3 -m pip install --quiet --user --break-system-packages git-filter-repo
export PATH="$HOME/.local/bin:$PATH"
command -v git-filter-repo >/dev/null || { echo "git-filter-repo not available" >&2; exit 1; }

[ -e "$OUT" ] && { echo "$OUT already exists. Remove it or pick another folder." >&2; exit 1; }
git clone --quiet --no-local "$SRC" "$OUT"
cd "$OUT"
git remote remove origin

PATTERN='CG-[A-Za-z0-9]{16,}'
BEFORE="$(git log --all -p | grep -cE "$PATTERN" || true)"
echo "key-like strings in history before: $BEFORE"
printf 'regex:%s==>CG-REDACTED\n' "$PATTERN" > ../.rwa-replacements.txt
git filter-repo --quiet --force --replace-text ../.rwa-replacements.txt
rm -f ../.rwa-replacements.txt

AFTER="$(git log --all -p | grep -cE "$PATTERN" || true)"
echo "key-like strings in history after:  $AFTER"
if [ "$AFTER" != "0" ]; then echo "Scrub failed. Do not publish." >&2; exit 1; fi
echo "commits: $(git rev-list --count --all) | clean copy at $OUT"
# Mark the last commit before the hackathon window so the README can state exactly what is new.
BASE="$(git rev-list -1 --before='2026-12-01T00:00:00Z' main)"
git tag pre-hackathon-baseline "$BASE"
echo "baseline tag pre-hackathon-baseline = $(git log -1 --format='%h %ad %s' --date=short "$BASE")"
echo "new work since then: git diff --stat pre-hackathon-baseline..main | tail -1"
git log --reverse --format='  %ad %h %s' --date=short pre-hackathon-baseline..main
echo
echo "Next: create a NEW empty public repo on GitHub, then:"
echo "  cd $OUT && git remote add origin <new repo url> && git push -u origin main"
