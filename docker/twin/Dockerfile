FROM ros:jazzy-ros-base@sha256:c3706ef0a0aa45413c07803cf433602f543b22e45b4855f6fca955c2d8ecc4e8 AS base

FROM base AS twin
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV DEBIAN_FRONTEND=noninteractive
ENV RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
ENV ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
ENV CYCLONEDDS_URI="<CycloneDDS><Domain Id='any'><Discovery><MaxAutoParticipantIndex>120</MaxAutoParticipantIndex></Discovery></Domain></CycloneDDS>"
ENV DISPLAY=:99 LIBGL_ALWAYS_SOFTWARE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    git sudo nodejs npm python3-flask python3-serial xvfb x11-utils x11vnc \
    ros-jazzy-nav2-msgs ros-jazzy-nav2-simple-commander ros-jazzy-rosapi \
    ros-jazzy-rosbridge-server ros-jazzy-rosidl-default-generators \
    ros-jazzy-web-video-server ros-jazzy-xacro
COPY tools /opt/manifest/tools
COPY releases /opt/manifest/releases
RUN bash /opt/manifest/tools/bootstrap_digital_twin.sh /opt/twin
# Use the operator UI working pin that includes the restricted bridge.
# Build it as its own ROS overlay using the UI repository's existing scripts.
ARG OAMR_UI_SHA=736c6c5bb446aafcb24045bd6e65a265dacb1437
RUN git init -q /opt/ui \
    && git -C /opt/ui fetch -q --depth 1 https://github.com/openAMRobot/openamrobot-ui.git "$OAMR_UI_SHA" \
    && git -C /opt/ui checkout -q FETCH_HEAD \
    && test "$(git -C /opt/ui rev-parse HEAD)" = "$OAMR_UI_SHA" \
    && printf '%s\n' "$OAMR_UI_SHA" > /opt/ui/commit.sha \
    && cd /opt/ui \
    && bash scripts/build_frontend.sh \
    && bash scripts/sync_frontend_to_ros.sh \
    && source /opt/ros/jazzy/setup.bash \
    && bash scripts/build_ros.sh
COPY docker/twin/start.sh docker/twin/ready.sh docker/twin/demo.sh /opt/compose/
ENTRYPOINT ["bash", "/opt/compose/start.sh"]

FROM ubuntu:24.04 AS viewer
RUN apt-get update && apt-get install -y --no-install-recommends novnc websockify \
    && rm -rf /var/lib/apt/lists/*
CMD ["websockify", "--web=/usr/share/novnc", "6080", "twin:5900"]

FROM nginx:stable-alpine AS ui
COPY docker/twin/ui.conf /etc/nginx/conf.d/default.conf
