# Manifest state

## v2.0.0-rc.1 pins (2026-11-20)

`releases/v2.0.0-rc.1.repos` moves from the 2026-10-19 candidate to the reviewed
main of each repository read on 2026-11-20, the same SHAs as
openamrobot-release `manifests/v2.0.0-rc.1.repos` (its parity check requires
it). openamrobot-embodied-ai joins both manifests, so they hold 14 entries; the
two counting tests follow. Source pins only, not release acceptance.

## OA-06 source drivers

The development and rc.1 manifests now contain 13 entries, adding pinned
SLAMTEC sllidar_ros2 and the Jazzy micro-ROS-Agent. Their SHAs match the OA-05
candidate. The 11 original development branches are unchanged. This PR is
based on main after OA-39 PR #17 merged and reuses the LiDAR selection from PR #11.

Full-SHA remote checks now fetch and verify the commit directly, avoiding the
vcstool 0.3.0 branch-tip bug tracked in #12. Branch/tag checks still use vcs.
Both run independently of the caller's local Git worktree context.

The dedicated Jazzy check imports the complete release workspace, reports all
discovered packages, then resolves and builds only the two source drivers.
It never connects to robot hardware. Full workspace installation/build still
depends on the separate UI rosdep declarations and OA-08 duplicate-package fix.

## OA-39 baseline

OA-39 added `releases/v2.0.0-rc.1.repos` alongside the development
manifest. Its original 11 repositories retain their paths and URLs and use full commit
SHAs. The 2026-10-19 snapshot agrees with the shared component revisions in
openamrobot-release PR #12. That builder also includes the drivers and
a separately pinned governance source outside the workspace scope.

The snapshot demonstrates a pinned checkout, not rc.1 acceptance. The final
release selection requires owner review and updates as outstanding fixes land.
Manifest PR #11 was closed as duplicate; the sllidar_ros2 pin 34300099 is on main through #18.
PR #13 has merged its ci/ros2-image.txt baseline; that file is preserved.
The dedicated driver job still uses its recorded upstream ROS digest.

Integrated main at 80161e5 on 2026-10-28 after the #17 squash merge.
Conflict resolution retains the 13-entry manifests and driver instructions;
no source pins changed. Full 40-character pins bypass vcstool validation.
Issue #12 closed with #19 (merged 2026-11-09): abbreviated SHAs use the advertised-tip fallback.

Alignment of 1 Nov 2026 (openAMRobot/.github#79): README driver notes and the
#11 note above, text only; no .repos file or pin changed.

Validation separates YAML/schema, immutable refs, source import, exact export,
package discovery and component builds. No hardware or safety implementation
is changed. Full workspace build and robot acceptance remain unverified here.


## Issue #12 abbreviated commit validation (31 Oct 2026)

PR #19 integrates main d9ab9db, including #18's 13-entry manifests and exact
fetch verification for full SHAs. Only abbreviated SHA failures matching the
vcstool 0.3.0 version_type crash use the advertised-tip fallback. Every entry
is rechecked from an isolated temporary directory; ambiguous prefixes, missing
refs, network failures and timeouts fail closed. The CLI remains executable.
Regression evidence is recorded in PR #19; live import and driver-build results
are separate hosted checks, never inferred from the unit tests.


## v2.0.0-rc.1 final pins and supported profile (26 Nov 2026)

`releases/v2.0.0-rc.1.repos`: platform `ddd20ab` (branch `release/2.0.0-rc.1`, `334e0ad` plus the documentation-only
cleanup openamr-platform-sw#210; platform `main` with #204 is not used) and upperbody `1ab45a6` (branch `release/2.0.0-rc.1`,
the merge of openamr-upperbody-sw#144; same tree as the tested head `729be2a`). Hardware `3394123` and UI `2cf9179`
are the merges of the publication cleanups (openamr-platform-hw#44, openamrobot-ui#65); both are source snapshots outside the supported profile. New `releases/v2.0.0-rc.1-digital-twin.repos`: the supported installation, six repositories
as the acceptance workflow builds them. New `tools/check_profile.py` with tests: pin agreement with the release
manifest and with the acceptance configuration, unique package providers. Local evidence: 53 unit tests pass (11 of them new); fresh
import of the profile, exact export matches, 26 package names, no duplicate. Not verified here: build, launch, gates
(reported on openamrobot-release#18). The other entries of the full file keep their pins of 20 Nov.

### Candidate 2 pins (26 Nov 2026)

Both files now pin platform `2ac4070` (openamr-platform-sw#211: SIL effective track 0.411 m, a calibration of the
twin; model keeps 0.400) and upperbody `6687f65` (openamr-upperbody-sw#146: platform and model pins on that commit,
spawn height 0.0). The paragraph above describes candidate 1 and is kept as history. Local evidence: 58 unit tests
pass; `check_profile.py --strict-model-pin` against the upperbody tree at `6687f65` passes (model pin equals the
platform pin); yamllint clean. Not verified here: clean install on these pins (hosted check on this pull request).

2026-11-26: clean-install second-launch CI fix. The arm-demo launch now explicitly
uses headless:=true, matching the first launch and avoiding Qt/xcb display failure
on runners. Regression test fails on the previous workflow and passes with the
fix. Candidate source/profile pins unchanged; hosted checks must rerun.
2026-11-26: clean-install arm demonstration. Run 45815162637 failed `scn03_arms_reach` in the `fast` profile with
`left_park_joints_not_moved = 2`: the default engine (DART) leaves joint 4 on its lower limit (openamr-upperbody-sw #126).
Not a relaunch defect. The second launch now uses the arguments of the scene test `scn15_grasp_fast` (Bullet Featherstone)
and runs `scn04_grasp`; `tests/test_clean_install_workflow.py` holds that.

### Documentation pin (28 Nov 2026)

`releases/v2.0.0-rc.1.repos` pins openamrobot-docs `19d5d2763699380507ed186dad94986570328518`, the squash merge of
openamrobot-docs#103, instead of `852c32c`. Owner decision of 28 Nov 2026: a confidential term must not be in any
public source, and the earlier docs snapshot contained it in two scripts. Only the docs line changes. The supported
Digital Twin profile does not include the docs repository and is unchanged, so the clean install does not run. The
rc.1 archive gets a new checksum in openamrobot-release.

### Hardware documentation pin (27 Nov 2026)

`releases/v2.0.0-rc.1.repos` pins openamr-platform-hw `bf9fefa0250e4e59d4de4e634461d30689944357`, the squash merge of
openamr-platform-hw#49 (public extracts of BOM Issue 7.15 and B-02 rev18.11; documentation only, not approval of
the electrical design). The supported Digital Twin profile does not include the hardware repository and is
unchanged. Local evidence: 58 tests pass; the snapshot files at that commit are byte-identical to the reviewed head
`aca1358`. The clean install runs on this pull request's new head. Approvals given on `442241a` apply to the
previous hardware pin and must be given again.


## README contributor box (7 December 2026)

Adds a short "Join the team" box near the top of README.md (QA, DevOps and releases track, good first issues, links to botshare.ai/contribute and the contributing guide). Documentation only; no code, dependency or CI change.

## v2.0.0-rc.2 working docs pin (8 December 2026)

`releases/v2.0.0-rc.2.repos` follows openamrobot-docs main from `77295bb` to
`99626e0`, the file-mode correction after the 8 December documentation refresh.
The other 13 pins are unchanged; 11 organization pins still match main and the
two upstream drivers keep their existing immutable refs. This is a working
snapshot before the 11 December code freeze, not qualification or acceptance.
At this checkpoint the RC.2 Digital Twin profile and qualification evidence were pending.

## RC.2 R1 qualification inputs (17 December 2026)

Upperbody is pinned to a2426e0 after both first-attempt rehearsals passed.
Platform SW 19c62eb and Interfaces 50ed777 remain the qualification pins.

## RC.2 Digital Twin clean-install profile

Added the six-source candidate profile and selected it in clean-install CI.
The bootstrap checks it against the frozen RC.2 inventory. Hosted and independent
install receipts are pending.

## Tested Gazebo builds from the dated ROS snapshot (23 December 2026, issue 40)

A ROS Jazzy sync between 20 and 22 December removed the three pinned Gazebo vendor
builds from packages.ros.org. Both clean-install jobs then stopped in step 2 of
`tools/bootstrap_digital_twin.sh` (strict mode), first seen on PR 39 on 22 December.
The pins are unchanged. When the builds are not in the apt index, the script now
takes them from the ROS snapshot of 2026-11-16: key checked by fingerprint, source
added for that step only, source and key removed again. A second run finds the
builds installed and needs neither place. If neither place has them, strict mode
still stops and the default mode still installs the current builds with a warning.
An exit handler removes the source, the key and the apt preference on any failure and
on HUP, INT and TERM, keeps the exit status, and removes only files this run created
(review of 24 December on PR 41). If one of the three files is there at the start, the
script stops and names the command that removes them. An exclusive lock on
`/etc/apt/sources.list.d` (`flock`, no lock file) is held from the start until that
cleanup, so a second run stops instead of sharing or removing the files.

Evidence: `tests/test_bootstrap_gazebo_pins.py` runs the script's decisions with
stand-ins for the system commands (no install, no network). The install itself is
checked only by the hosted clean-install workflow; see the pull request for its
result on the head. The snapshot keeps a date for at least six months and its
signing key expires on 2027-06-01 (both as recorded in openamr-platform-sw PR 163,
not checked again here), so this source must be replaced before then. While the
snapshot is in use, apt takes all `ros-jazzy-gz-*-vendor` packages from it, not only
the three pinned ones: that is the Gazebo set of the last green clean install before
the sync (20 December, run 50695307776). Everything else, including
`ros-jazzy-gz-ros2-control`, is the current build. Simulation tooling only: not
hardware, physical or safety evidence.
