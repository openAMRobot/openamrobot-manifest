# One-command Digital Twin rehearsal

From the manifest checkout, run:

```sh
docker compose up --build --wait --wait-timeout 360
```

Open the dashboard at http://localhost:5050 and the read-only simulator display
at http://localhost:6080/vnc.html, then select Connect in noVNC. A separate
command runs the demo inside the already-running Twin container:

```sh
docker compose exec -T twin bash /opt/compose/demo.sh
docker compose down
```

Pass requires both `scn01_drive` and `scn16_lift_stops` to print PASS and the
demo to exit zero. The first build needs internet access and an amd64 Linux
Docker engine with space for ROS, Gazebo and the UI build. The draft uses the
published rc.1 Twin profile and the pinned working UI as rehearsal inputs. Code freeze and
qualification still require an RC.2 Twin profile and evidence on that profile.

All ROS processes, the UI server and rosbridge run in the Twin container.
The UI service proxies HTTP and the WebSocket expected by the pinned client.
The viewer uses noVNC/websockify and a read-only VNC backend in the Twin,
following the Upperbody devcontainer's browser-desktop approach.
Host ports bind to loopback. The Compose project is for isolated simulation.

CI builds the three images, starts them, checks the HTTP endpoints and
WebSocket upgrade, and runs both demo scenarios. Keep the CI output and
Compose logs with the clean-machine rehearsal receipt.
