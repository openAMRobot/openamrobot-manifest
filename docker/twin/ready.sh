#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
source /opt/twin/install/setup.bash
curl -fsS --max-time 2 http://127.0.0.1:5050/ >/dev/null
python3 - <<'PY'
import socket
import time
import rclpy
from rosgraph_msgs.msg import Clock

for port in (5900, 9090):
    with socket.create_connection(("127.0.0.1", port), timeout=1):
        pass
rclpy.init()
node = rclpy.create_node("compose_readiness")
observed = set()
subscription = node.create_subscription(
    Clock, "/clock", lambda msg: observed.add((msg.clock.sec, msg.clock.nanosec)), 10
)
deadline = time.monotonic() + 5
while len(observed) < 2 and time.monotonic() < deadline:
    rclpy.spin_once(node, timeout_sec=0.25)
node.destroy_node()
rclpy.shutdown()
raise SystemExit(0 if len(observed) >= 2 else 1)
PY
