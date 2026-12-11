#!/usr/bin/env bash
# Push the current branch, integrating CI digest commits first.
set -euo pipefail
BR=arena/ab0c7f8f-immersiveportalsfork
git fetch -q origin "$BR"
git rebase -q "origin/$BR" || { echo "rebase conflict"; exit 1; }
git push -q origin "HEAD:$BR"
echo "pushed $(git rev-parse --short HEAD)"
