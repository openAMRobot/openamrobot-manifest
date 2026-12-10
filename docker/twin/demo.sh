#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
source /opt/twin/install/setup.bash
log_dir="$(mktemp -d /tmp/compose-demo.XXXXXX)"
printf 'Scenario receipts: %s\n' "$log_dir"
failed=0
for scenario in scn01_drive scn16_lift_stops; do
  log="$log_dir/$scenario.log"
  if timeout 600 ros2 run openamrobot_build1_scene run_scenario.py "$scenario" --log-dir "$log_dir" \
      2>&1 | tee "$log" && grep -Eq "^BUILD1 $scenario RESULT PASS([ :]|$)" "$log"; then
    printf '%s PASS\n' "$scenario"
  else
    printf '%s did not pass\n' "$scenario" >&2
    failed=1
  fi
done
exit "$failed"
