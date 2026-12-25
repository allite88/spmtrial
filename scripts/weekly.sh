#!/bin/bash
# Weekly update, run on the owner's Mac (the source does not answer GitHub's servers).
# launchd starts it every Monday; it can also be run by hand:  bash scripts/weekly.sh
# Steps: get the latest code -> read new papers -> count PDF pages -> leave out deleted files -> rebuild -> check every page -> publish.
# Nothing is published when a step fails or a page has a problem.
set -euo pipefail
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin:/opt/homebrew/bin" GIT_TERMINAL_PROMPT=0
cd "$(dirname "$0")/.."
REMOTE=https://allite88@github.com/allite88/spmtrial.git
echo "=== $(date '+%F %T') start"
git checkout -q -- data; git pull -q --ff-only "$REMOTE" main
last=$(cat data/last-crawl.txt 2>/dev/null || echo 2000-01-01)
age=$(( ( $(date +%s) - $(date -j -f %F "$last" +%s) ) / 86400 ))
if [ "$age" -lt 5 ] && [ "${1:-}" != "--now" ]; then
  git push -q --dry-run "$REMOTE" main && echo "last update $age day(s) ago: nothing to do (push access OK)"; exit 0
fi
python3 scripts/update.py
[ "$(cat data/last-crawl.txt)" = "$(date +%F)" ] || { echo "source could not be read: nothing published"; exit 1; }
python3 scripts/pagecount.py | tail -1 || true
python3 scripts/deadlinks.py --recent
python3 scripts/build.py | grep '^Built'
python3 scripts/audit.py --local --extra data/published-pages.txt --out /tmp/spmtrial-audit.csv | tee /tmp/spmtrial-audit.txt
grep -q '; 0 with problems' /tmp/spmtrial-audit.txt && grep -q 'broken internal links: \[\]' /tmp/spmtrial-audit.txt || { echo "page problems: nothing published"; exit 1; }
git add data/pages.json data/urls.txt data/pagecount.json data/page-dates.json data/last-crawl.txt data/dead-links.json data/quiz-ids.json data/published-pages.txt data/changes-*.txt
git diff --cached --quiet || git commit -qm "Weekly update $(date +%F)"
git push -q "$REMOTE" main
echo "=== $(date '+%F %T') published"
