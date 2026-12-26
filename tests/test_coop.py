import threading
import time
from datetime import datetime

import pytest

import config
import event_logger
import main_system
import motion_sound_system
import sprayer
import sunset_sunrise_control as sun

RETRACT = [(config.RELAY_1_PIN, 0), (config.RELAY_2_PIN, 0)]
EXTEND = [(config.RELAY_1_PIN, 1), (config.RELAY_2_PIN, 1)]


def at(monkeypatch, hour, minute=0):
    class FakeDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return tz.localize(datetime(2025, 5, 4, hour, minute))
    monkeypatch.setattr(sun, "datetime", FakeDatetime)


def wait_until(condition, timeout=3):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.01)
    return False


def actuator_moves(hw):
    relays = [w for w in hw.writes if w[0] in (config.RELAY_1_PIN, config.RELAY_2_PIN)]
    return relays[:2]


@pytest.fixture
def manual():
    """A running coop in manual mode, switched between day and night by hand."""
    coop = main_system.CoopSystem()
    coop.manual_mode, coop.manual_daytime = True, True
    thread = threading.Thread(target=coop.run, daemon=True)
    thread.start()
    yield coop
    coop.shutdown.set()
    thread.join(5)
    assert not thread.is_alive()


@pytest.mark.parametrize("hour,day", [(3, False), (10, True), (18, True), (22, False)])
def test_schedule_works_offline(monkeypatch, hour, day):
    at(monkeypatch, hour)
    assert sun.SunriseSunsetController().is_daytime() is day


def test_utc_times_become_local(monkeypatch):
    class Reply:
        def raise_for_status(self):
            pass

        def json(self):
            return {"results": {"sunrise": "2025-05-03T11:55:00+00:00",
                                "sunset": "2025-05-04T01:32:00+00:00"}}
    monkeypatch.setattr(sun.requests, "get", lambda *a, **k: Reply())
    s = sun.SunriseSunsetController()
    assert (s.sunrise.hour, s.sunrise.minute) == (6, 55)
    assert (s.sunset.hour, s.sunset.minute) == (20, 32)
    assert not s.needs_update()


def test_day_opens_and_night_closes(hardware):
    coop = main_system.CoopSystem()
    coop.open_coop()
    assert actuator_moves(hardware) == RETRACT
    hardware.writes.clear()
    coop.close_coop()
    assert actuator_moves(hardware) == EXTEND
    hardware.writes.clear()
    coop.close_coop()                       # Already closed: must not move again
    assert actuator_moves(hardware) == []


def test_reboot_at_night_closes_door(hardware):
    main_system.CoopSystem().close_coop()
    assert actuator_moves(hardware) == EXTEND


def test_deterrents_run_at_night_and_stop_by_day(hardware, manual):
    assert wait_until(lambda: manual.coop_closed is False)
    hardware.levels[config.PIR_PIN] = 1
    time.sleep(0.3)
    assert event_logger.fetch_events(event_logger.MOTION_EVENT) == []   # Quiet by day

    manual.manual_daytime = False
    assert wait_until(lambda: event_logger.fetch_events(event_logger.MOTION_EVENT))
    assert manual.coop_closed is True

    manual.manual_daytime = True
    assert wait_until(lambda: manual.coop_closed is False)
    seen = len(event_logger.fetch_events(event_logger.MOTION_EVENT))
    time.sleep(0.5)
    assert len(event_logger.fetch_events(event_logger.MOTION_EVENT)) == seen
    assert hardware.levels[config.LIGHT_PIN] == 1                       # Light left off


def test_counter_needs_both_sensors(hardware, manual):
    ir, limit = config.IR_SENSOR_PIN, config.LIMIT_SWITCH_PIN
    assert wait_until(lambda: manual.coop_closed is False)
    hardware.levels[ir] = 0
    time.sleep(0.6)                         # Longer than the window: one sensor only
    hardware.levels[ir] = 1
    time.sleep(0.2)
    assert manual.combo_count == 0

    hardware.levels[ir] = 0
    time.sleep(0.1)
    hardware.levels[limit] = 0
    assert wait_until(lambda: manual.combo_count == 1)
    time.sleep(0.8)                         # Chicken lingers: still one
    assert manual.combo_count == 1


def test_switches_toggle_mode_and_time(hardware):
    coop = main_system.CoopSystem()
    thread = threading.Thread(target=coop.monitor_switches, daemon=True)
    thread.start()

    def press(pin):
        time.sleep(0.25)
        hardware.levels[pin] = 0
        time.sleep(0.25)
        hardware.levels[pin] = 1
    press(config.DAY_NIGHT_SWITCH_PIN)
    assert coop.manual_daytime is True      # Ignored in auto
    press(config.MODE_SWITCH_PIN)
    assert coop.manual_mode is True
    press(config.DAY_NIGHT_SWITCH_PIN)
    assert coop.manual_daytime is False
    coop.shutdown.set()
    thread.join(2)


def test_every_deterrent_fires(hardware):
    motion_sound_system.run_deterrents()
    assert (config.LIGHT_PIN, 0) in hardware.writes
    assert (config.SPRAYER_SERVO_PIN, sprayer.PULL_US) in hardware.servo
    assert any(pin == config.WING_SERVO_PINS[0] for pin, _ in hardware.servo)


def test_no_pin_is_used_twice():
    pins = [v for k, v in vars(config).items() if k.endswith("_PIN")]
    pins += config.WING_SERVO_PINS
    assert len(pins) == len(set(pins))


def test_manual_menu_loads():
    import manual_override
    assert callable(manual_override.manual_menu)
