# keep the watch page up (restarts if it dies). launch_all.sh starts this next to the eval.
R="$(cd "$(dirname "$0")/../../.." && pwd)"
while true; do
  python3 "$R/docs/W11/remote_eval/watch_view.py" 8894 "${EP:-$R/Mirobot_data/W11/inference/episodes.jsonl}" >>/tmp/watch_view.log 2>&1
  sleep 5
done
