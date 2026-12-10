#!/usr/bin/env bash
set -eo pipefail

source /opt/ros/jazzy/setup.bash
source /opt/twin/install/setup.bash
pids=()
shutdown() {
  trap - EXIT INT TERM
  for pid in "${pids[@]}"; do kill -INT -- "-$pid" 2>/dev/null || true; done
  wait || true
}
trap shutdown EXIT
trap 'exit 143' TERM
trap 'exit 130' INT

setsid Xvfb "$DISPLAY" -screen 0 1280x800x24 -nolisten tcp &
pids+=("$!")
for _ in {1..30}; do
  if xdpyinfo >/dev/null 2>&1; then break; fi
  sleep 1
done
xdpyinfo >/dev/null

setsid x11vnc -display "$DISPLAY" -rfbport 5900 -forever -shared -viewonly -nopw &
pids+=("$!")
setsid ros2 launch openamrobot_build1_scene build1.launch.py profile:=fast headless:=false rviz:=true &
pids+=("$!")
setsid bash -c 'source /opt/ui/ros2/install/local_setup.bash; exec ros2 launch openamr_ui_bringup ui.launch.py' &
pids+=("$!")

# A managed process exiting invalidates the stack, even on a clean exit.
wait -n "${pids[@]}"
exit 1
