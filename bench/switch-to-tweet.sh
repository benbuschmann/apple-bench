#!/usr/bin/env bash
# One-off: when a model's in-flight IFEval (core suite) finishes, stop that core suite and start the tweet suite.
#   bench/switch-to-tweet.sh <system|core> <ifeval results dir> <inspect model string>
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; model=$1; dir=$2; imodel=$3
cd "$ROOT"
while true; do
  st=$(uv run python -c "
import glob,sys
from inspect_ai.log import read_eval_log
f=sorted(glob.glob('$dir/*.eval'))[-1]; print(read_eval_log(f,header_only=True).status)" 2>/dev/null)
  [[ "$st" == success || "$st" == error || "$st" == cancelled ]] && break
  sleep 60
done
echo "$(date +%T) $model ifeval finished ($st); switching to tweet suite"
pkill -f "inspect-run $model core"; sleep 1
pkill -f "inspect eval .*--model $imodel "; sleep 3
bench/inspect-run "$model" tweet > "results/inspect/$model-tweet-$(date +%Y%m%d-%H%M).log" 2>&1
echo "$(date +%T) $model tweet suite exited $?"
