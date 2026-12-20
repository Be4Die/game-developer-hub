#!/bin/bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
cd "${1:-"$here/../../../../src/moderation"}"
overlay="$(mktemp)"
trap 'rm -f "$overlay"' EXIT
python3 -c 'import json,sys,os; print(json.dumps({"Replace":{os.path.abspath("internal/service/workflow_test.go"):sys.argv[1]}}))' "$here/workflow_test.go" > "$overlay"
go test -overlay="$overlay" -count=1 -v -run '^TestCourseReview$' ./internal/service
