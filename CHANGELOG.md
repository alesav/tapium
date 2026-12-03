# Changelog

All notable changes to this project are documented here.
Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

## [0.2.1] - 2026-12-03

### Fixed
- Pin `uiautomator2<3.8`: 3.8.0 no longer bundles the on-device agent apk, so `tapium setup` / `uiautomator2 init` failed on every fresh install.
- CI: ruff rule set pinned explicitly so a newer ruff can't break lint.

## [0.2.0] - 2026-12-03

### Added
- `long_press`, `multi_tap` (double-submit probe), `wait_for_any` (race several
  outcomes), `find_nodes` (list unlabeled views), `open_url` (deep links; the
  URL is shell-quoted so `&` survives), `restart_app` (force-stop + relaunch,
  keeps data) and `logcat` (read/clear recent device logs).
- `tap`, `long_press` and `multi_tap` accept an optional `wait_for` /
  `wait_for_any` (+ `wait_timeout`, `wait_substring`) to act and wait in one call.

## [0.1.0]

### Added
- Initial public release as **Tapium**.
- `tapium.py` — single-file, JSON-in/JSON-out Android device controller
  built on `uiautomator2`: `tap`, `input_text`, `input_sequence`,
  `clear_text`, `swipe`, `drag`, `pinch`, `press_key`, `wait_for`,
  `screenshot`, `dump_ui`, `screen_on`, `tap_selector`, `reset_app`,
  `uninstall_app`, `launch_app`, `install_app`, `set_location`.
- `api.py` — example backend-API client showing the pattern for pairing
  `tapium.py` with a backend for agent-driven test setup/verification
  (fully mocked out of the box, no real backend required).
- Test suite (`tests/`) covering the pure parsing/selection logic and a
  representative slice of actions against a fake in-memory device — no
  real Android device needed to run it.
- GitHub Actions CI (lint + compile check + tests across Python 3.10–3.12).
- `CONTRIBUTING.md`, issue templates, PR template.
