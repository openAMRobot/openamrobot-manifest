# openamrobot-manifest

Workspace manifest for the OpenAMRobot ecosystem: the repositories and versions that make up a full source checkout.

> [!TIP]
> **Join the team.** This repository is part of the OpenAMRobot track **QA, DevOps and releases**. The manifest that pins every repository into one reproducible build, so a release means the same robot for everyone. Most tasks start in simulation, no hardware needed. Take a [good first issue](https://github.com/search?q=org%3AopenAMRobot+label%3A%22good+first+issue%22+state%3Aopen&type=issues), open a draft pull request, and grow from one issue to owning a module. A maintainer answers within two working days, and contributors are credited on the [Team page](https://botshare.ai/team).
>
> **[See all ten tracks →](https://botshare.ai/contribute)** · **[Contributing guide →](CONTRIBUTING.md)**

> **Status:** Active

## Assemble the workspace

    mkdir -p ~/oamr_ws && cd ~/oamr_ws
    vcs import . < /path/to/openamrobot.repos
    colcon build

ROS 2 packages land in `src/`; additional UI ROS packages are discovered under `ui/` when colcon runs at the workspace root. Firmware, hardware and docs use their own build procedures. Import and discovery do not establish that a full workspace build passes.

## Pinned release checkout (OA-39)

`openamrobot.repos` remains the development manifest and may track branches.
## Supported Digital Twin profile (v2.0.0-rc.1)

[`releases/v2.0.0-rc.1-digital-twin.repos`](releases/v2.0.0-rc.1-digital-twin.repos) is the supported installation of the
Digital Twin release candidate: ROS 2 Jazzy, Gazebo Harmonic, CycloneDDS. It holds the six repositories that the Baseline 1
acceptance workflow of the pinned upperbody commit checks out, at the same commits and the same paths. Nothing else is
supported in rc.1: no operator UI, no MuJoCo or Isaac Sim, no camera-driven manipulation, no hardware.

Install and build it on Ubuntu 24.04 (x86_64) with one transparent script. It uses `sudo` only for `apt` and
`rosdep init`, and prints every step:

```bash
git clone https://github.com/openAMRobot/openamrobot-manifest.git
cd openamrobot-manifest
bash tools/bootstrap_digital_twin.sh ~/oamr_dt_ws
```

The script adds the ROS 2 apt source, installs ROS 2 Jazzy and the Gazebo Harmonic builds the release was tested on,
imports the six repositories at their pinned commits, checks the result, installs the dependencies and builds. At the
end it prints the commands to start the twin.

`packages.ros.org` keeps only the newest build of a package, so a ROS sync can remove the tested Gazebo builds from it.
The script then takes them from the dated ROS snapshot repository (`snapshots.ros.org`, snapshot 2026-11-16): it
fetches the snapshot signing key, checks its fingerprint, adds the snapshot as an apt source for this one step and
removes the source and the key again. In that step the Gazebo libraries (`ros-jazzy-gz-*-vendor`) come from the same
snapshot, so the set matches the one the release was tested on. Only if neither place has the tested builds does it install the current ones,
and it says so; the release was not tested on those.

If the script fails or you press Ctrl-C while the snapshot is in use, it removes the source, the key and the apt
preference before it stops. Only a hard kill or a power cut can leave them behind. The next run then stops at the start
and prints the command that removes them. It never deletes a file that it did not create itself. Only one run at a time
can install the packages: a second run on the same machine stops with a message until step 2 of the first is done.

What the script leaves on your machine besides the workspace: the ROS 2 apt source, the installed packages, and an
`apt-mark hold` on three Gazebo packages (`ros-jazzy-gz-sim-vendor`, `ros-jazzy-gz-tools-vendor`,
`ros-jazzy-sdformat-vendor`). The hold keeps `apt upgrade` from replacing the builds the release was tested on. It is
only set when those tested builds were installed; in the fallback case (current builds, with a warning) nothing is
held. Inspect it with `apt-mark showhold` and release it with
`sudo apt-mark unhold ros-jazzy-gz-sim-vendor ros-jazzy-gz-tools-vendor ros-jazzy-sdformat-vendor`.
When the snapshot was used, the packages `gnupg` and `ca-certificates` are also installed if they were missing; the
snapshot source, its key and its apt preference are not left behind.
`OAMR_GZ_PIN=strict bash tools/bootstrap_digital_twin.sh ...` stops with an error instead of falling back to the
current builds.

Now, in every new terminal:

```bash
source /opt/ros/jazzy/setup.bash
source ~/oamr_dt_ws/install/setup.bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
ros2 launch openamrobot_build1_scene build1.launch.py profile:=fast rviz:=true
```

and, in a second terminal with the same three lines first, a first demonstration (the base drives to a goal):

```bash
ros2 run openamrobot_build1_scene run_scenario.py scn01_drive
```

The workflow `Digital Twin clean install` runs exactly this in two fresh environments: bootstrap, a second bootstrap,
headless launch, advancing `/clock`, `/robot_description`, TF with `base_link`, and the drive scenario. It is simulation
evidence only. The manual equivalent of the import and check steps:

```bash
mkdir -p ~/oamr_dt_ws && cd ~/oamr_dt_ws
vcs import . < /absolute/path/releases/v2.0.0-rc.1-digital-twin.repos
python3 /absolute/path/tools/check_profile.py /absolute/path/releases/v2.0.0-rc.1-digital-twin.repos \
  --release /absolute/path/releases/v2.0.0-rc.1.repos --workspace .
```

`check_profile.py` fails when a pin differs from the release manifest, when a pin differs from what the acceptance workflow
and `pins.yaml` of the imported upperbody commit name, or when two packages in the workspace provide the same ROS package
name. It is a text and file check; it builds and runs nothing. The build and launch steps are in the release notes of
`openamrobot-release`.

The full file below is the source inventory of the release archive. It is not a buildable workspace: `openamr_ui_msgs`
is provided by both `openamrobot-interfaces` and `openamrobot-ui` there.

[`releases/v2.0.0-rc.1.repos`](releases/v2.0.0-rc.1.repos) is a separate candidate
snapshot for v2.0.0-rc.1: platform and upperbody software on their `release/2.0.0-rc.1` branches, the other repositories at reviewed commits. All 14 entries use full 40-character commit SHAs and
retain the development manifest's repository URLs and checkout paths.

From this repository, validate the snapshot:

```sh
python3 -m unittest discover -s tests -v
python3 tools/check_manifest.py --offline releases/v2.0.0-rc.1.repos
python3 tools/check_release_manifest.py releases/v2.0.0-rc.1.repos --development openamrobot.repos
```

Import into a **new, empty** workspace, then compare the exact checkout:

```sh
mkdir -p ~/oamr_rc1_ws
vcs import ~/oamr_rc1_ws < releases/v2.0.0-rc.1.repos
vcs export --exact ~/oamr_rc1_ws > /tmp/rc1-exact.repos
python3 tools/check_release_manifest.py releases/v2.0.0-rc.1.repos --exact-export /tmp/rc1-exact.repos
cd ~/oamr_rc1_ws
colcon list
```

The strict release checker rejects branches, tags and abbreviated hashes;
comparison with an exact export rejects changed, missing or extra repositories.
The network import/export stage is separate from offline YAML validation.
It also avoids the vcstool 0.3.0 `vcs validate` bug for advertised commit hashes
tracked in [issue #12](https://github.com/openAMRobot/openamrobot-manifest/issues/12).
Development validation retains its existing remote check.

The shared component pins agree with the OA-05 candidate in
[release PR #12](https://github.com/openAMRobot/openamrobot-release/pull/12).
Both manifests now include the OA-06 driver sources; the release bundle also
includes a separately pinned governance export.

This snapshot is not final rc.1 acceptance. Package discovery exposes the known
duplicate `openamr_ui_msgs` under `src/` and `ui/` (OA-08); the manifest does not
hide UI packages or resolve that build issue. Updating a release snapshot
requires a reviewed PR with explicit replacement SHAs and fresh exact-export
evidence. Future release versions should get their own `.repos` file.

## RC.2 Digital Twin candidate

Use the [six-repository profile](releases/v2.0.0-rc.2-digital-twin.repos) in a new workspace from the checkout containing this profile:

```sh
bash tools/bootstrap_digital_twin.sh "$HOME/oamr_rc2_ws" releases/v2.0.0-rc.2-digital-twin.repos
```

The [full RC.2 inventory](releases/v2.0.0-rc.2.repos) is for archive packaging. Import the Digital Twin profile for the build to avoid the duplicate package documented in [OA-08](https://github.com/openAMRobot/openamrobot-manifest/issues/8).

## Jazzy source drivers (OA-06)

Both manifests include these source-only dependencies:

| Package / checkout path | Upstream | Pinned commit |
|---|---|---|
| `sllidar_ros2` / `src/sllidar_ros2` | [SLAMTEC](https://github.com/Slamtec/sllidar_ros2) | `34300099fadfc772965962dec837bf436706188f` |
| `micro_ros_agent` / `src/micro_ros_agent` | [micro-ROS Jazzy](https://github.com/micro-ROS/micro-ROS-Agent/tree/jazzy) | `7c932329ad5591ef23942ef1962534258c16b000` |

`sllidar_ros2` drives the 2.0 navigation LiDAR, the SLAMTEC RPLIDAR S3
(S3M1-R2), over USB through a USB to UART adapter at 1,000,000 baud; it
publishes `/scan` in `lidar_link`.
`micro_ros_agent` connects the base controller: micro-ROS runs over UDP on
Ethernet between the MCU and the Jetson; USB is for the bench only.

For these packages, source import replaces attempts to install the driver
itself through apt or a rosdep rule. Rosdep still installs their declared
dependencies; `--ignore-src` recognizes packages present in the workspace.

On Ubuntu 24.04 with ROS 2 Jazzy installed, prepare the build tools and index:

```sh
sudo apt-get update
sudo apt-get install build-essential cmake git python3-colcon-common-extensions python3-rosdep python3-vcstool python3-yaml
# Run once if /etc/ros/rosdep/sources.list.d/20-default.list is absent:
sudo rosdep init
rosdep update --rosdistro jazzy
```

From this manifest repository, build and verify the drivers in a new workspace:

```sh
bash tools/verify_jazzy_drivers.sh releases/v2.0.0-rc.1.repos ~/oamr_driver_ws ~/oamr_driver_evidence
```

This imports the complete release manifest and records an exact export and
root package discovery. It then runs rosdep install/check and colcon build
with explicit base paths for the two drivers, sources their installation,
and confirms that `sllidar_node` and `micro_ros_agent` executables are installed.
It does not hide other packages or start hardware. The selected driver build
does not establish that the full workspace builds; OA-08 and the UI dependency
declarations remain separate issues.

The SLAMTEC package declares BSD; retain its original LICENSE and bundled SDK
notices. micro-ROS-Agent is Apache-2.0 and retains its third-party notices.
Only repository references are added here. The micro-ROS upstream superbuild
downloads further dependencies during compilation; these source pins do not
claim a hermetic or reproducible binary build.

## Validate the manifest

Requires Python 3 with PyYAML, `yamllint` and `vcstool`:

    python3 -m unittest discover -s tests -v
    python3 tools/check_manifest.py openamrobot.repos

`check_manifest.py` reports three stages separately: `yamllint` (syntax, duplicate keys), `strict` (duplicate-key-rejecting loader and manifest structure) and `remote` (branch/tag checks with `vcs validate`, full-SHA checks with an exact Git fetch and commit verification). Remote checks need network; `--offline` reports them as SKIPPED. These checks do not import a workspace, discover packages or build; run `vcs import`, `colcon list` and `colcon build` for those.

Part of the OpenAMRobot ecosystem: https://github.com/openAMRobot

## Ownership, licensing, and contributions

OpenAMRobot is a project initiated, operated, and controlled by **Botshare LTD** (Cyprus Company ID HE479056). Botshare LTD owns the original OpenAMRobot material it created or that was assigned to it, and holds a permanent, sublicensable licence to contributions whose authors keep ownership. Third-party material remains subject to its respective ownership, licences, and notices.

Original OpenAMRobot software and firmware are licensed under MIT, documentation under CC BY 4.0, and hardware design source under CERN-OHL-P-2.0, as mapped in [`LICENSING.md`](LICENSING.md). Public distribution grants the permissions stated in the applicable licence; it does not transfer ownership of underlying copyright, trademarks, patents, or other intellectual property.

Accepted external contributions require DCO sign-off and an applicable Individual or Corporate Contributor Agreement. See the organization [IP Policy](https://github.com/openAMRobot/.github/blob/main/IP_POLICY.md), [Contribution Guide](https://github.com/openAMRobot/.github/blob/main/CONTRIBUTING.md), and [Contributor Agreement Process](https://github.com/openAMRobot/.github/blob/main/CLA.md).

## ROS 2 CI image

The candidate ROS 2 Jazzy CI image is pinned by its immutable
OCI digest in [ci/ros2-image.txt](ci/ros2-image.txt).

Use this exact image reference for reproducible contributor
development and CI environments. The candidate is pending
workspace integration and contributor-gate validation.

The image pin is separate from openamrobot.repos, which tracks
source repositories.
