# CLAUDE.md

Context for Claude Code when working *in this repo checkout*. Tapium is a
single-file CLI (`tapium.py`) that drives a real Android device over
ADB/uiautomator2 — useful both for developing the tool itself and for
actually operating the connected phone (e.g. "install Pinterest", "open
Settings and enable dark mode").

Note this file only reaches an agent whose working directory is this
checkout. For the far more common case — someone who just ran
`pip install tapium` with no repo in sight — the CLI is self-documenting
instead: `tapium help` (or `--help`/`-h`) prints the full action reference
from anywhere, no file needed. Point people at that command rather than
this file when they haven't cloned the repo.

## Running actions

An Android device is expected to already be set up (USB debugging on,
`uiautomator2` agent installed — see `AGENTS.md` if `tapium doctor` reports
otherwise). Tapium is installed via `pip install tapium` (or `pip install -e .`
from this repo), which puts a `tapium` command on PATH — use that:

```bash
tapium '<json_action>'
```

(Running from source without installing: swap in `python3 tapium.py` instead
of `tapium` in every example below — behaves identically.)

Every response is one JSON object on stdout; exit code `0` means `"ok": true`,
`1` means `"ok": false`. Always check `ok` before assuming an action worked.

Sanity-check the connection first if anything seems off:

```bash
tapium doctor
```

## Installing an app (Play Store, no APK needed)

The common ask "install X" — use `install_app` with `name`, not `apk_path`:

```bash
tapium '{"action":"install_app","name":"Pinterest","launch":true}'
```

This drives the real Play Store UI (search → app page → tap Install → poll
until done) and returns the resolved package id, e.g.:

```json
{"ok": true, "name": "Pinterest", "package": "com.pinterest"}
```

`launch:true` opens the app immediately after install. Omit it to just
install. To install from a local APK instead, use `apk_path` (see the
`install_app` docstring in `tapium.py` for the full option set — `package`,
`reinstall_first`, etc.).

Implementation notes (only matter if this flow breaks):
- The underlying intent is pinned to `-p com.android.vending` — without
  that, devices with more than one app store (e.g. Xiaomi/MIUI's bundled
  GetApps) can silently hijack the `market://` intent and open the wrong
  store instead of Google Play.
- Since the caller gives a display name rather than a package id, the
  installed package is recovered by diffing `adb shell pm list packages`
  before/after — that's why `package` is `null` in the response if the
  diff came up empty (e.g. the app was already installed, or install
  failed after the button tap).

## Full action reference

Run `tapium help` for every action (`tap`, `input_text`, `swipe`, `dump_ui`,
`uninstall_app`, `set_location`, etc.) — it prints the module docstring at
the top of `tapium.py`, kept authoritative there rather than duplicated here.

## Cleaning up after test installs

If an app was installed just to test something (not a real user request),
uninstall it afterward rather than leaving it on the device:

```bash
tapium '{"action":"uninstall_app","package":"com.pinterest"}'
```
