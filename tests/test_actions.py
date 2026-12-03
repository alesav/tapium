"""
Tests for a representative slice of tapium.py's action_* functions, using
the FakeDevice from conftest.py in place of a real uiautomator2.Device.
These aren't exhaustive over every action (some, like action_install_app
and action_set_location, are heavily side-effecting and real-device
dependent — lower value to unit test) but cover the core tap/type/swipe/
wait_for surface plus every action's own input-validation error paths.
"""

import json as _json

from conftest import FakeDevice, FakeUIObject
import tapium


# ── action_tap ────────────────────────────────────────────────────────────────

def test_action_tap_by_text_clicks_computed_center():
    xml = """<hierarchy>
      <node text="Sign in" content-desc="" class="android.widget.Button"
            clickable="true" bounds="[100,200][300,260]" />
    </hierarchy>"""
    d = FakeDevice(xml=xml)
    result = tapium.action_tap(d, {"text": "Sign in"})
    assert result["ok"] is True
    assert result["coords"] == [200, 230]
    assert ("click", 200, 230) in d.calls


def test_action_tap_by_coords_bypasses_lookup():
    d = FakeDevice()
    result = tapium.action_tap(d, {"coords": [540, 1200]})
    assert result["ok"] is True
    assert ("click", 540, 1200) in d.calls


def test_action_tap_missing_element_fails_cleanly():
    d = FakeDevice(xml="<hierarchy></hierarchy>")
    result = tapium.action_tap(d, {"text": "Nope"})
    assert result["ok"] is False
    assert "not found" in result["error"]


def test_action_tap_requires_text_or_coords():
    result = tapium.action_tap(None, {})
    assert result["ok"] is False
    assert "requires" in result["error"]


# ── action_input_text ─────────────────────────────────────────────────────────

def test_action_input_text_requires_text():
    result = tapium.action_input_text(None, {})
    assert result["ok"] is False
    assert "requires" in result["error"]


def test_action_input_text_sends_keys_without_a_field():
    d = FakeDevice()
    result = tapium.action_input_text(d, {"text": "hello@example.com"})
    assert result["ok"] is True
    assert ("send_keys", "hello@example.com") in d.calls


def test_action_input_text_clears_before_typing_when_requested():
    d = FakeDevice()
    tapium.action_input_text(d, {"text": "new value", "clear": True})
    assert ("clear_text",) in d.calls
    # clear must happen before the new text is sent
    clear_idx = d.calls.index(("clear_text",))
    send_idx = d.calls.index(("send_keys", "new value"))
    assert clear_idx < send_idx


def test_action_input_text_focuses_field_by_hint_first():
    xml = """<hierarchy>
      <node text="" content-desc="" class="android.widget.EditText" hint="Email"
            clickable="true" bounds="[50,300][1000,360]" />
    </hierarchy>"""
    d = FakeDevice(xml=xml)
    result = tapium.action_input_text(d, {"field": "Email", "text": "a@b.com"})
    assert result["ok"] is True
    # (50+1000)//2, (300+360)//2
    assert ("click", 525, 330) in d.calls


def test_action_input_text_reports_error_when_field_not_found():
    d = FakeDevice(xml="<hierarchy></hierarchy>")
    result = tapium.action_input_text(d, {"field": "Nope", "text": "x"})
    assert result["ok"] is False
    assert "Nope" in result["error"]


# ── action_swipe ──────────────────────────────────────────────────────────────

def test_action_swipe_up_uses_upper_and_lower_quarter_of_screen():
    d = FakeDevice(width=1080, height=2400)
    result = tapium.action_swipe(d, {"direction": "up"})
    assert result["ok"] is True
    cx = 540
    assert ("swipe", cx, 1800, cx, 600, 0.3) in d.calls


def test_action_swipe_rejects_unknown_direction():
    d = FakeDevice()
    result = tapium.action_swipe(d, {"direction": "diagonal"})
    assert result["ok"] is False
    assert "Unknown direction" in result["error"]


# ── action_drag / action_pinch ────────────────────────────────────────────────

def test_action_drag_requires_start_and_end():
    result = tapium.action_drag(None, {"start": [0, 0]})
    assert result["ok"] is False
    assert "requires" in result["error"]


def test_action_drag_calls_device_drag_with_given_points():
    d = FakeDevice()
    result = tapium.action_drag(d, {"start": [10, 20], "end": [30, 40], "duration": 0.9})
    assert result["ok"] is True
    assert ("drag", 10, 20, 30, 40, 0.9) in d.calls


def test_action_pinch_rejects_invalid_direction():
    result = tapium.action_pinch(None, {"direction": "sideways"})
    assert result["ok"] is False
    assert "in" in result["error"] or "out" in result["error"]


def test_action_pinch_out_spreads_points_apart():
    d = FakeDevice(width=1000, height=1000)
    result = tapium.action_pinch(d, {"direction": "out", "percent": 100})
    assert result["ok"] is True
    gesture_call = next(c for c in d.calls if c[0] == "gesture")
    (start1, start2, end1, end2), _kwargs = gesture_call[1], gesture_call[2]
    start_span = abs(start2[0] - start1[0])
    end_span = abs(end2[0] - end1[0])
    assert end_span > start_span  # fingers end up farther apart than they started


# ── action_press_key ──────────────────────────────────────────────────────────

def test_action_press_key_rejects_unknown_key():
    result = tapium.action_press_key(None, {"key": "volume_up"})
    assert result["ok"] is False
    assert "Unknown key" in result["error"]


def test_action_press_key_presses_known_key():
    d = FakeDevice()
    result = tapium.action_press_key(d, {"key": "back"})
    assert result["ok"] is True
    assert ("press", "back") in d.calls


# ── action_wait_for ───────────────────────────────────────────────────────────

def test_action_wait_for_success():
    d = FakeDevice(selector_result=FakeUIObject(exists=True))
    result = tapium.action_wait_for(d, {"text": "Home", "timeout": 1})
    assert result["ok"] is True
    assert result["found"] == "Home"


def test_action_wait_for_timeout_reports_failure():
    d = FakeDevice(selector_result=FakeUIObject(exists=False))
    result = tapium.action_wait_for(d, {"text": "Never Appears", "timeout": 0.01})
    assert result["ok"] is False
    assert "did not appear" in result["error"]


def test_action_wait_for_requires_text():
    result = tapium.action_wait_for(None, {})
    assert result["ok"] is False
    assert "requires" in result["error"]


# ── action_reset_app / action_uninstall_app ──────────────────────────────────

def test_action_reset_app_requires_package():
    result = tapium.action_reset_app(None, {})
    assert result["ok"] is False
    assert "requires" in result["error"]


def test_action_reset_app_clears_and_relaunches():
    d = FakeDevice()
    result = tapium.action_reset_app(d, {"package": "com.example.app"})
    assert result["ok"] is True
    assert ("app_clear", "com.example.app") in d.calls
    assert ("app_start", "com.example.app") in d.calls


def test_action_uninstall_app_requires_package():
    result = tapium.action_uninstall_app(None, {})
    assert result["ok"] is False


def test_action_uninstall_app_calls_device():
    d = FakeDevice()
    result = tapium.action_uninstall_app(d, {"package": "com.example.app"})
    assert result["ok"] is True
    assert ("app_uninstall", "com.example.app") in d.calls


# ── action_launch_app ─────────────────────────────────────────────────
# The install-check inside launch_app shells out to `adb` via
# _installed_packages(); monkeypatched here so these stay hermetic unit
# tests rather than depending on a real device, consistent with the rest
# of this file (see module docstring).

def test_action_launch_app_requires_package():
    result = tapium.action_launch_app(None, {})
    assert result["ok"] is False
    assert "requires" in result["error"]


def test_action_launch_app_starts_installed_app(monkeypatch):
    monkeypatch.setattr(tapium, "_installed_packages", lambda: {"com.example.app"})
    d = FakeDevice()
    result = tapium.action_launch_app(d, {"package": "com.example.app"})
    assert result["ok"] is True
    assert ("app_start", "com.example.app") in d.calls


def test_action_launch_app_reports_not_installed(monkeypatch):
    monkeypatch.setattr(tapium, "_installed_packages", lambda: set())
    d = FakeDevice()
    result = tapium.action_launch_app(d, {"package": "com.example.app"})
    assert result["ok"] is False
    assert "not installed" in result["error"]
    assert ("app_start", "com.example.app") not in d.calls


def test_action_launch_app_does_not_block_on_installed_packages_check_failure(monkeypatch):
    # If the pm list packages probe itself blows up, launch_app should still
    # attempt the launch rather than failing on a diagnostic-only check.
    def boom():
        raise RuntimeError("adb not available")
    monkeypatch.setattr(tapium, "_installed_packages", boom)
    d = FakeDevice()
    result = tapium.action_launch_app(d, {"package": "com.example.app"})
    assert result["ok"] is True
    assert ("app_start", "com.example.app") in d.calls


def test_action_launch_app_wait_for_found(monkeypatch):
    monkeypatch.setattr(tapium, "_installed_packages", lambda: {"com.example.app"})
    d = FakeDevice(selector_result=FakeUIObject(exists=True))
    result = tapium.action_launch_app(d, {"package": "com.example.app", "wait_for": "Home"})
    assert result["ok"] is True


def test_action_launch_app_wait_for_not_found(monkeypatch):
    monkeypatch.setattr(tapium, "_installed_packages", lambda: {"com.example.app"})
    d = FakeDevice(selector_result=FakeUIObject(exists=False))
    result = tapium.action_launch_app(d, {"package": "com.example.app", "wait_for": "Home", "timeout": 0.01})
    assert result["ok"] is False
    assert "not found" in result["error"]


# ── long_press / multi_tap ────────────────────────────────────────────────────

BUTTON_XML = """<hierarchy>
  <node text="Hold me" content-desc="" class="android.widget.Button"
        clickable="true" bounds="[100,200][300,260]" />
</hierarchy>"""


def test_long_press_by_text_holds_at_center_with_default_duration():
    d = FakeDevice(xml=BUTTON_XML)
    r = tapium.action_long_press(d, {"text": "Hold me"})
    assert r["ok"] is True and r["coords"] == [200, 230]
    assert ("long_click", 200, 230, 3.0) in d.calls


def test_long_press_by_coords_and_custom_duration():
    d = FakeDevice()
    r = tapium.action_long_press(d, {"coords": [10, 20], "duration": 1.5})
    assert r["ok"] is True
    assert ("long_click", 10, 20, 1.5) in d.calls


def test_long_press_validation_errors():
    assert "requires" in tapium.action_long_press(FakeDevice(), {})["error"]
    assert "not found" in tapium.action_long_press(FakeDevice(), {"text": "x"})["error"]


def test_multi_tap_fires_count_clicks(monkeypatch):
    monkeypatch.setattr(tapium.time, "sleep", lambda s: None)
    d = FakeDevice(xml=BUTTON_XML)
    r = tapium.action_multi_tap(d, {"text": "Hold me", "count": 3})
    assert r["ok"] is True and r["taps"] == 3
    assert d.calls.count(("click", 200, 230)) == 3


def test_multi_tap_requires_count_of_two_or_more():
    assert "count" in tapium.action_multi_tap(FakeDevice(), {"coords": [1, 1], "count": 1})["error"]


# ── post-tap wait ─────────────────────────────────────────────────────────────

def test_tap_wait_for_gates_ok_on_the_wait_outcome(monkeypatch):
    monkeypatch.setattr(tapium.time, "sleep", lambda s: None)
    d = FakeDevice(xml=BUTTON_XML)
    ok = tapium.action_tap(d, {"text": "Hold me", "wait_for": "Hold me", "wait_timeout": 0.1})
    assert ok["ok"] is True and ok["wait_ok"] is True
    bad = tapium.action_tap(d, {"text": "Hold me", "wait_for": "Never there", "wait_timeout": 0.05})
    assert bad["ok"] is False and bad["wait_ok"] is False and "wait_error" in bad


# ── wait_for_any ──────────────────────────────────────────────────────────────

def test_wait_for_any_returns_first_match_and_supports_substring():
    d = FakeDevice(xml=BUTTON_XML)
    r = tapium.action_wait_for_any(d, {"texts": ["Nope", "Hold me"], "timeout": 1})
    assert r["ok"] is True and r["matched"] == "Hold me"
    r = tapium.action_wait_for_any(d, {"texts": ["hold"], "timeout": 1, "substring": True})
    assert r["ok"] is True


def test_wait_for_any_times_out_and_validates(monkeypatch):
    monkeypatch.setattr(tapium.time, "sleep", lambda s: None)
    r = tapium.action_wait_for_any(FakeDevice(xml=BUTTON_XML), {"texts": ["Nope"], "timeout": 0})
    assert r["ok"] is False and "Nope" in r["error"]
    assert "texts" in tapium.action_wait_for_any(FakeDevice(), {})["error"]


# ── find_nodes ────────────────────────────────────────────────────────────────

def test_find_nodes_includes_unlabeled_views_and_filters_by_size():
    xml = """<hierarchy>
      <node class="android.widget.ImageView" resource-id="app:id/ticket" bounds="[0,0][700,700]" package="app"/>
      <node class="android.widget.ImageView" resource-id="app:id/icon" bounds="[0,0][50,50]" package="app"/>
      <node class="android.widget.TextView" bounds="[0,0][900,100]" package="com.android.systemui"/>
    </hierarchy>"""
    d = FakeDevice(xml=xml)
    r = tapium.action_find_nodes(d, {"className": "ImageView", "min_width": 600})
    assert [n["resource_id"] for n in r["nodes"]] == ["app:id/ticket"]
    assert tapium.action_find_nodes(d, {"resourceId": "icon"})["nodes"][0]["width"] == 50


# ── open_url / restart_app / logcat ───────────────────────────────────────────

def test_open_url_shell_quotes_the_url_so_ampersands_survive(monkeypatch):
    seen = {}

    class R:
        returncode, stdout, stderr = 0, "", ""

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        return R()

    monkeypatch.setattr(tapium.subprocess, "run", fake_run)
    monkeypatch.setattr(tapium.time, "sleep", lambda s: None)
    r = tapium.action_open_url(FakeDevice(), {"url": "https://x.io/r?a=1&b=2", "package": "com.x"})
    assert r["ok"] is True
    cmd = seen["cmd"]
    assert cmd[-2] == "-d" and cmd[-1] == "'https://x.io/r?a=1&b=2'"   # -d <url> last, URL quoted
    assert cmd.index("-p") < cmd.index("-d")
    assert "requires" in tapium.action_open_url(FakeDevice(), {})["error"]


def test_restart_app_stops_then_starts_without_clearing(monkeypatch):
    monkeypatch.setattr(tapium.time, "sleep", lambda s: None)
    d = FakeDevice()
    r = tapium.action_restart_app(d, {"package": "com.x"})
    assert r["ok"] is True
    assert ("app_stop", "com.x") in d.calls and ("app_start", "com.x") in d.calls
    assert not any(c[0] == "app_clear" for c in d.calls)
    assert "requires" in tapium.action_restart_app(d, {})["error"]


def test_logcat_filters_tails_and_validates_level(monkeypatch):
    class R:
        returncode, stderr = 0, ""
        stdout = "a ReactNativeJS boom\nb other\nc ReactNativeJS again\n"

    monkeypatch.setattr(tapium.subprocess, "run", lambda cmd, **kw: R())
    r = tapium.action_logcat(FakeDevice(), {"filter": "reactnativejs", "lines": 1, "level": "w"})
    assert r["ok"] is True and r["total_matching"] == 2 and r["lines"] == ["c ReactNativeJS again"]
    assert tapium.action_logcat(FakeDevice(), {"level": "Z"})["ok"] is False
    assert tapium.action_logcat(FakeDevice(), {"clear": True})["cleared"] is True


# ── run_steps ─────────────────────────────────────────────────────────────────


def _screen(*labels):
    nodes = "".join(f'<node text="{t}" class="android.widget.TextView" bounds="[0,0][10,10]" />' for t in labels)
    return f"<hierarchy>{nodes}</hierarchy>"


def test_run_steps_runs_in_order_and_returns_a_compact_result():
    d = FakeDevice(xml=_screen("Home", "Home", "Menu"))
    r = tapium.action_run_steps(d, {"steps": [{"action": "tap", "coords": [1, 2]}, {"action": "tap", "coords": [3, 4]}]})
    assert r["ok"] is True and r["completed"] == 2 and r["total"] == 2
    assert [c for c in d.calls if c[0] == "click"] == [("click", 1, 2), ("click", 3, 4)]
    assert r["screen_labels"] == ["Home", "Menu"]               # de-duplicated labels, not element dicts
    assert "screen" not in r and all("screen" not in x for x in r["results"])
    assert "screen" in tapium.action_run_steps(d, {"steps": [{"action": "tap", "coords": [1, 2]}], "full_screen": True})


def test_run_steps_stops_at_first_failure_unless_told_otherwise():
    d = FakeDevice(xml=_screen("Home"))
    steps = [{"action": "tap", "text": "Missing"}, {"action": "tap", "coords": [9, 9]}]
    r = tapium.action_run_steps(d, {"steps": steps})
    assert r["ok"] is False and r["failed_at"] == 0 and len(r["results"]) == 1
    assert "not found" in r["results"][0]["error"]
    assert ("click", 9, 9) not in d.calls
    r = tapium.action_run_steps(d, {"steps": steps, "stop_on_error": False})
    assert r["ok"] is False and len(r["results"]) == 2 and r["results"][1]["ok"] is True
    assert ("click", 9, 9) in d.calls


def test_run_steps_landmark_and_sleep(monkeypatch):
    slept = []
    monkeypatch.setattr(tapium.time, "sleep", lambda s: slept.append(s))
    d = FakeDevice(xml=_screen("Welcome back!"))
    r = tapium.action_run_steps(d, {"steps": [{"sleep": 1.5}, {"action": "tap", "coords": [1, 1]}], "landmark": "Welcome back!"})
    assert r["ok"] is True and r["landmark_ok"] is True and 1.5 in slept
    r = tapium.action_run_steps(d, {"steps": [{"action": "tap", "coords": [1, 1]}], "landmark": "Nope", "landmark_timeout": 0})
    assert r["ok"] is False and r["landmark_ok"] is False and "Nope" in r["landmark_error"]


def test_run_steps_validation():
    d = FakeDevice()
    assert "non-empty" in tapium.action_run_steps(d, {})["error"]
    assert "unknown action" in tapium.action_run_steps(d, {"steps": [{"action": "nope"}]})["error"]
    assert "nested" in tapium.action_run_steps(d, {"steps": [{"action": "run_steps", "steps": []}]})["error"]
    assert "must be an object" in tapium.action_run_steps(d, {"steps": ["tap"]})["error"]
    assert "no 'vars_file'" in tapium.action_run_steps(d, {"steps": [{"action": "input_text", "text": "${users.default.email}"}]})["error"]


def test_run_steps_recipe_file_with_vars_never_leaks_the_secret(tmp_path):
    secret = "Sup3r$ecret-pw"
    (tmp_path / "devbox.json").write_text(_json.dumps({"users": {"default": {"email": "a@b.c", "password": secret}}}))
    (tmp_path / "recipe.json").write_text(_json.dumps({
        "steps": [{"action": "input_text", "field": "Password", "text": "${users.default.password}"}],
        "landmark": "Done"}))
    d = FakeDevice(xml=_screen("Done"))
    r = tapium.action_run_steps(d, {"file": str(tmp_path / "recipe.json"), "vars_file": str(tmp_path / "devbox.json")})
    # no field named Password on the fake screen -> the step fails, but the error must not contain the secret
    assert secret not in _json.dumps(r)
    r2 = tapium.action_run_steps(d, {"file": str(tmp_path / "recipe.json"), "vars_file": str(tmp_path / "devbox.json"), "stop_on_error": False})
    assert secret not in _json.dumps(r2)


def test_run_steps_secret_is_typed_but_redacted_from_errors(tmp_path):
    secret = "Sup3r$ecret-pw"
    (tmp_path / "v.json").write_text(_json.dumps({"p": {"w": secret}}))
    d = FakeDevice(xml=_screen("x"))
    r = tapium.action_run_steps(d, {"vars_file": str(tmp_path / "v.json"), "steps": [{"action": "tap", "text": "go ${p.w}"}]})
    assert r["ok"] is False and "***" in r["results"][0]["error"] and secret not in _json.dumps(r)


def test_run_steps_variable_errors_happen_before_anything_runs(tmp_path):
    (tmp_path / "v.json").write_text(_json.dumps({"a": {"b": "x"}}))
    d = FakeDevice()
    r = tapium.action_run_steps(d, {"vars_file": str(tmp_path / "v.json"), "steps": [{"action": "tap", "coords": [1, 1]}, {"action": "tap", "text": "${a.nope}"}]})
    assert r["ok"] is False and "a.nope" in r["error"] and not [c for c in d.calls if c[0] == "click"]
    assert "Could not read" in tapium.action_run_steps(d, {"steps": [{"action": "tap", "coords": [1, 1]}], "vars_file": str(tmp_path / "missing.json")})["error"]
    assert "Could not read recipe" in tapium.action_run_steps(d, {"file": str(tmp_path / "missing.json")})["error"]
