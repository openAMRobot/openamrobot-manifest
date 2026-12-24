#!/usr/bin/env bash
# Supported installation of the OpenAMRobot Digital Twin on Ubuntu 24.04 (noble), x86_64.
# ROS 2 Jazzy, Gazebo Harmonic, CycloneDDS. The commands and the pinned versions are those of the Baseline 1
# acceptance workflow of openamr-upperbody-sw. Safe to run again: every step is idempotent.
#
#   bash tools/bootstrap_digital_twin.sh [WORKSPACE] [PROFILE]
#
# WORKSPACE defaults to ~/oamr_dt_ws, PROFILE to releases/v2.0.0-rc.1-digital-twin.repos beside this script.
# Needs sudo for apt package installation and rosdep init only. The tested Gazebo builds come from packages.ros.org
# or, when a ROS sync has removed them there, from the dated ROS snapshot repository. OAMR_GZ_PIN=strict makes a
# missing tested Gazebo build an error instead of a warning (CI uses strict). Simulation only: nothing here is
# hardware, physical acceptance or safety evidence.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${1:-$HOME/oamr_dt_ws}"
PROFILE="$(realpath "${2:-$HERE/../releases/v2.0.0-rc.1-digital-twin.repos}")"
RELEASE="$HERE/../releases/v2.0.0-rc.1.repos"
if [[ "${PROFILE##*/}" == v2.0.0-rc.2-digital-twin.repos ]]; then
  RELEASE="$HERE/../releases/v2.0.0-rc.2.repos"
fi

ROS_APT_SOURCE_VERSION=1.3.0
GZ_SIM_VENDOR=0.0.13-1noble.20261031.125555
GZ_TOOLS_VENDOR=0.0.8-1noble.20261025.230735
SDFORMAT_VENDOR=0.0.14-1noble.20261031.120928
# The ROS snapshot that holds exactly the three builds above (openamr-platform-sw #267). snapshots.ros.org keeps
# a dated snapshot for at least six months. To move the pins, pick a snapshot date and the builds it lists.
ROS_SNAPSHOT_DATE=2026-11-16
ROS_SNAPSHOT_KEY=4B63CF8FDE49746E98FA01DDAD19BAB3CBF125EA
ROS_SNAPSHOT_LIST=/etc/apt/sources.list.d/oamr-ros-snapshot.list
ROS_SNAPSHOT_KEYRING=/usr/share/keyrings/oamr-ros-snapshot.gpg
ROS_SNAPSHOT_PREFS=/etc/apt/preferences.d/oamr-ros-snapshot
# The Gazebo libraries come from the same snapshot as the three builds, so the whole set is the tested one. The
# pattern leaves out ros-jazzy-gz-ros2-control, which must match the ros2_control of the main index.
ROS_SNAPSHOT_PACKAGES="ros-jazzy-gz-*-vendor ros-jazzy-sdformat-vendor"
PACKAGES="openamrobot_build1_scene openamrobot_station_alignment"

step() { printf '\n=== %s\n' "$*"; }

# One run at a time, from here until the snapshot is removed again in step 2. The lock is on the apt source folder:
# every user can read it, it is always there, and no lock file is left behind. It ends with the script at the latest.
LOCK_TARGET=/etc/apt/sources.list.d
exec {LOCK_FD}< "$LOCK_TARGET"
if ! flock --exclusive --nonblock "$LOCK_FD"; then
  echo "ERROR: another run of this script is installing packages on this machine. Wait until it is done, then start again." >&2
  exit 1
fi

# The snapshot files this run has created, and its temporary folder for the key. Whatever ends the script, on_exit
# removes them and keeps the exit status. A file that was there before is never removed: the script stops instead.
SNAPSHOT_CREATED=()
SNAPSHOT_TMP=

# create_snapshot_file PATH: takes note of the file, then writes stdin to it. Never in a pipeline: the note would be
# made in a subshell and lost.
create_snapshot_file() {
  if sudo test -e "$1"; then echo "$1 is already there." >&2; return 1; fi
  SNAPSHOT_CREATED+=("$1")
  sudo tee "$1" > /dev/null || return 1
  sudo chmod 0644 "$1"
}

remove_ros_snapshot() {
  [ "${#SNAPSHOT_CREATED[@]}" -gt 0 ] || return 0
  sudo rm -f "${SNAPSHOT_CREATED[@]}" || return 1
  SNAPSHOT_CREATED=()
  sudo apt-get update
}

on_exit() {
  local status=$?
  trap '' HUP INT TERM  # a second Ctrl-C must not stop the removal
  [ -z "$SNAPSHOT_TMP" ] || rm -rf "$SNAPSHOT_TMP" || true
  if [ "${#SNAPSHOT_CREATED[@]}" -gt 0 ]; then
    echo "The script stops with status ${status}: removing the ROS snapshot source, its key and its apt preference." >&2
    remove_ros_snapshot || echo "WARNING: the cleanup did not finish. Run: sudo rm -f ${ROS_SNAPSHOT_LIST} ${ROS_SNAPSHOT_PREFS} ${ROS_SNAPSHOT_KEYRING} && sudo apt-get update" >&2
  fi
  exit "$status"
}
trap on_exit EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

for file in "$ROS_SNAPSHOT_LIST" "$ROS_SNAPSHOT_PREFS" "$ROS_SNAPSHOT_KEYRING"; do
  if sudo test -e "$file"; then
    echo "ERROR: ${file} is already there. An earlier run was killed before it could clean up, or someone else made the file." >&2
    echo "If you do not need it, run this and start again: sudo rm -f ${ROS_SNAPSHOT_LIST} ${ROS_SNAPSHOT_PREFS} ${ROS_SNAPSHOT_KEYRING} && sudo apt-get update" >&2
    exit 1
  fi
done

step "1/6 ROS 2 Jazzy from packages.ros.org"
sudo apt-get update
sudo apt-get install -y curl locales software-properties-common python3-pip
sudo add-apt-repository -y universe
if ! dpkg -s ros2-apt-source > /dev/null 2>&1; then
  curl --fail --location --retry 5 --retry-delay 5 -o /tmp/ros2-apt-source.deb \
    "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.noble_all.deb"
  sudo dpkg -i /tmp/ros2-apt-source.deb
fi
sudo apt-get update
sudo apt-get install -y ros-jazzy-ros-base ros-dev-tools python3-vcstool
sudo rosdep init 2> /dev/null || echo "rosdep init: already initialized"

step "2/6 Gazebo Harmonic, pinned vendor builds"
GZ_PINS=("ros-jazzy-gz-sim-vendor=${GZ_SIM_VENDOR}" "ros-jazzy-gz-tools-vendor=${GZ_TOOLS_VENDOR}" "ros-jazzy-sdformat-vendor=${SDFORMAT_VENDOR}")

# True when all three tested builds are already installed, so a second run needs no package index at all.
pins_installed() {
  local spec
  for spec in "${GZ_PINS[@]}"; do
    [ "$(dpkg-query -W -f='${db:Status-Status} ${Version}' "${spec%%=*}" 2> /dev/null)" = "installed ${spec#*=}" ] || return 1
  done
}

# True when all three tested builds are in the apt index; names the missing ones.
pins_in_index() {
  local spec versions missing=0
  for spec in "${GZ_PINS[@]}"; do
    versions="$(apt-cache madison "${spec%%=*}" | awk '{print $3}')"
    grep -qxF "${spec#*=}" <<< "$versions" || { missing=1; echo "not in the apt index: $spec"; }
  done
  return "$missing"
}

# packages.ros.org keeps only the newest build of a package. The dated ROS snapshot repository keeps the builds
# of that day. Its source is added for this step only, with its signing key checked by fingerprint, and removed again.
# While it is there, apt takes the Gazebo libraries from it too, not only the three pinned packages.
add_ros_snapshot() {
  local tmp fpr
  echo "Adding the ROS snapshot of ${ROS_SNAPSHOT_DATE} for this step: it holds the tested Gazebo builds."
  sudo apt-get install -y ca-certificates gnupg || return 1
  SNAPSHOT_TMP="$(mktemp -d)" || return 1
  tmp="$SNAPSHOT_TMP"
  mkdir -m 700 "$tmp/gnupg" || return 1
  curl --fail --silent --show-error --location --retry 5 --retry-delay 5 -o "$tmp/key.asc" \
    "https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x${ROS_SNAPSHOT_KEY}" || return 1
  gpg --homedir "$tmp/gnupg" --batch --yes --dearmor -o "$tmp/key.gpg" "$tmp/key.asc" || return 1
  fpr="$(gpg --homedir "$tmp/gnupg" --batch --show-keys --with-colons "$tmp/key.gpg" | awk -F: '$1=="fpr"{print $10; exit}')"
  if [ "$fpr" != "$ROS_SNAPSHOT_KEY" ]; then
    echo "The snapshot key fingerprint '${fpr}' is not ${ROS_SNAPSHOT_KEY}: the snapshot is not used." >&2
    return 1
  fi
  create_snapshot_file "$ROS_SNAPSHOT_KEYRING" < "$tmp/key.gpg" || return 1
  create_snapshot_file "$ROS_SNAPSHOT_LIST" \
    <<< "deb [signed-by=${ROS_SNAPSHOT_KEYRING}] http://snapshots.ros.org/jazzy/${ROS_SNAPSHOT_DATE}/ubuntu noble main" || return 1
  create_snapshot_file "$ROS_SNAPSHOT_PREFS" \
    <<< "Package: ${ROS_SNAPSHOT_PACKAGES}"$'\nPin: origin snapshots.ros.org\nPin-Priority: 1001' || return 1
  sudo apt-get update || return 1
}

sudo apt-mark unhold ros-jazzy-gz-sim-vendor ros-jazzy-gz-tools-vendor ros-jazzy-sdformat-vendor > /dev/null 2>&1 || true
snapshot_added=0
if pins_installed; then
  echo "The tested Gazebo vendor builds are already installed."
  sudo apt-mark hold ros-jazzy-gz-sim-vendor ros-jazzy-gz-tools-vendor ros-jazzy-sdformat-vendor
else
  pinned_available=1
  if ! pins_in_index; then
    pinned_available=0
    snapshot_added=1
    if add_ros_snapshot && pins_in_index; then
      pinned_available=1
    else
      echo "WARNING: the ROS snapshot of ${ROS_SNAPSHOT_DATE} did not provide the tested Gazebo builds."
    fi
  fi
  if [ "$pinned_available" -eq 1 ]; then
    sudo apt-get install -y --allow-downgrades "${GZ_PINS[@]}"
    sudo apt-mark hold ros-jazzy-gz-sim-vendor ros-jazzy-gz-tools-vendor ros-jazzy-sdformat-vendor
  elif [ "${OAMR_GZ_PIN:-warn}" = "strict" ]; then
    remove_ros_snapshot || true
    echo "ERROR: the tested Gazebo vendor builds are in neither the apt index nor the ROS snapshot of ${ROS_SNAPSHOT_DATE}, and OAMR_GZ_PIN=strict." >&2
    exit 1
  else
    # Neither source has the tested builds: the current ones are installed and the difference is stated; the
    # release was not qualified on them.
    echo "WARNING: installing the current Gazebo Harmonic vendor builds instead of the tested ones."
    echo "WARNING: the pinned Gazebo vendor versions are gz-sim ${GZ_SIM_VENDOR}, gz-tools ${GZ_TOOLS_VENDOR}, sdformat ${SDFORMAT_VENDOR}."
    remove_ros_snapshot
    snapshot_added=0
    sudo apt-get install -y ros-jazzy-gz-sim-vendor ros-jazzy-gz-tools-vendor ros-jazzy-sdformat-vendor
  fi
fi
if [ "$snapshot_added" -eq 1 ]; then
  remove_ros_snapshot
fi
flock --unlock "$LOCK_FD"
dpkg-query -W -f='installed: ${Package} ${Version}\n' ros-jazzy-gz-sim-vendor ros-jazzy-gz-tools-vendor ros-jazzy-sdformat-vendor

step "3/6 Import the pinned sources into ${WORKSPACE}"
mkdir -p "$WORKSPACE"
vcs import "$WORKSPACE" < "$PROFILE"
vcs export --exact "$WORKSPACE" > "$WORKSPACE/exact.repos"
python3 "$HERE/check_release_manifest.py" "$PROFILE" --exact-export "$WORKSPACE/exact.repos"
python3 "$HERE/check_profile.py" "$PROFILE" --release "$RELEASE" --workspace "$WORKSPACE"

step "4/6 Dependencies"
# shellcheck disable=SC1091
set +u; source /opt/ros/jazzy/setup.bash; set -u
cd "$WORKSPACE"
rosdep update --rosdistro jazzy
# shellcheck disable=SC2086
paths=$(colcon list --base-paths src --packages-up-to $PACKAGES --paths-only)
# shellcheck disable=SC2086
rosdep install --rosdistro jazzy --from-paths $paths --ignore-src -y -r
sudo apt-get install -y python3-can ros-jazzy-ros-gz ros-jazzy-gz-ros2-control ros-jazzy-navigation2 ros-jazzy-nav2-bringup \
  ros-jazzy-moveit ros-jazzy-joint-state-publisher ros-jazzy-rmw-cyclonedds-cpp ros-jazzy-rviz2 iproute2 can-utils
sudo apt-get install -y "linux-modules-extra-$(uname -r)" || echo "linux-modules-extra-$(uname -r) not installed: the firmware_sil profile needs the vcan module"

step "5/6 Build"
# shellcheck disable=SC2086
colcon build --base-paths src --packages-up-to $PACKAGES --event-handlers console_cohesion+

step "6/6 Done"
cat <<EOF
Workspace: $WORKSPACE
Exact sources: $WORKSPACE/exact.repos

In every new terminal:
  source /opt/ros/jazzy/setup.bash
  source $WORKSPACE/install/setup.bash
  export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
  export CYCLONEDDS_URI='<CycloneDDS><Domain Id="any"><Discovery><MaxAutoParticipantIndex>120</MaxAutoParticipantIndex></Discovery></Domain></CycloneDDS>'

Start the twin with RViz and the device emulators (needs five virtual CAN interfaces, set up once per boot;
the script calls sudo without a password prompt, so run sudo -v first):
  sudo -v
  ros2 run openamrobot_build1_scene setup_vcan_all.sh
  ros2 launch openamrobot_build1_scene build1.launch.py rviz:=true

Simplest start, without virtual CAN (no firmware in the loop):
  ros2 launch openamrobot_build1_scene build1.launch.py profile:=fast rviz:=true

Run a scenario against the running launch, in a second terminal:
  ros2 run openamrobot_build1_scene run_scenario.py --list
  ros2 run openamrobot_build1_scene run_scenario.py scn01_drive
EOF
