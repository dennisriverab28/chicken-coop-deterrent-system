"""Chicken coop controller.

DAY   -> door open, chicken counter on, deterrents off
NIGHT -> door closed, chicken counter off, deterrents on

Merges Dennis Rivera's integration ("Main final") with Saheel Faisal's revision of it
(`modified_main.py`), which added the clean day/night hand-off for the motion thread.
"""
import threading
import time

import RPi.GPIO as GPIO

from config import (ACTUATOR_TRAVEL_S, COMBO_WINDOW_S, DAY_NIGHT_SWITCH_PIN,
                    DOOR_REVERSED, IR_SENSOR_PIN, LIMIT_SWITCH_PIN, MODE_SWITCH_PIN,
                    STEPPER_RUN_S)
from event_logger import COUNT_EVENT, log_event
from motion_sound_system import motion_handler
from relay_polarity_control import PolarityRelayController
from relay_stepper_control import RelayStepperController
from sunset_sunrise_control import SunriseSunsetController

POLL_S = 0.05


def pressed(pin):
    """Every switch and door sensor on the coop pulls its pin LOW when active."""
    return GPIO.input(pin) == GPIO.LOW


class CoopSystem:
    def __init__(self):
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        for pin in (LIMIT_SWITCH_PIN, MODE_SWITCH_PIN, DAY_NIGHT_SWITCH_PIN):
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(IR_SENSOR_PIN, GPIO.IN)

        self.actuator = PolarityRelayController()
        self.stepper = RelayStepperController()
        self.sun = SunriseSunsetController()

        self.shutdown = threading.Event()
        self.coop_closed = None      # Unknown at boot, so the first pass always moves the door
        self.manual_mode = False
        self.manual_daytime = True
        self.combo_count = 0

    # --- Door ---
    def _move_door(self, opening):
        retract = opening != DOOR_REVERSED
        try:
            self.actuator.retract() if retract else self.actuator.extend()
            time.sleep(ACTUATOR_TRAVEL_S)
        finally:
            self.actuator.stop()
        self.stepper.power_on()
        try:
            self.stepper.rotate("cw" if retract else "ccw", STEPPER_RUN_S)
        finally:
            self.stepper.power_off()

    def open_coop(self):
        if self.coop_closed is False:
            return
        self._move_door(opening=True)
        self.coop_closed = False
        log_event("Coop Opened", "Daytime")
        print("[COOP] Open.")

    def close_coop(self):
        if self.coop_closed is True:
            return
        self._move_door(opening=False)
        self.coop_closed = True
        log_event("Coop Closed", "Nighttime")
        print("[COOP] Closed.")

    # --- Day / night ---
    def is_daytime(self):
        return self.manual_daytime if self.manual_mode else self.sun.is_daytime()

    def monitor_switches(self):
        """Toggle mode or day/night when a switch goes from released to pressed."""
        was_mode, was_day_night = pressed(MODE_SWITCH_PIN), pressed(DAY_NIGHT_SWITCH_PIN)
        while not self.shutdown.wait(0.1):
            mode, day_night = pressed(MODE_SWITCH_PIN), pressed(DAY_NIGHT_SWITCH_PIN)
            if mode and not was_mode:
                self.manual_mode = not self.manual_mode
                print(f"[MODE] {'MANUAL' if self.manual_mode else 'AUTO'}")
            if day_night and not was_day_night and self.manual_mode:
                self.manual_daytime = not self.manual_daytime
                print(f"[TIME] {'DAY' if self.manual_daytime else 'NIGHT'}")
            was_mode, was_day_night = mode, day_night

    def refresh_sun_times(self):
        """Fetch new sun times in the background so a slow network can't stall the coop."""
        while not self.shutdown.wait(30):
            if self.sun.needs_update():
                self.sun.fetch_sun_times()

    # --- Chicken counter ---
    def _keep_counting(self):
        return self.is_daytime() and not self.shutdown.is_set()

    def count_chickens(self):
        """Count a chicken only when the IR beam and limit switch agree within the window."""
        print("[COUNTER] Active.")
        while self._keep_counting():
            ir, limit = pressed(IR_SENSOR_PIN), pressed(LIMIT_SWITCH_PIN)
            if ir or limit:
                deadline = time.monotonic() + COMBO_WINDOW_S
                while not (ir and limit) and time.monotonic() < deadline:
                    ir = ir or pressed(IR_SENSOR_PIN)
                    limit = limit or pressed(LIMIT_SWITCH_PIN)
                    time.sleep(POLL_S)
                if ir and limit:
                    self.combo_count += 1
                    print(f"[COUNTER] Chicken counted. Total: {self.combo_count}")
                    log_event(COUNT_EVENT, self.combo_count)
                else:
                    print("[COUNTER] Ignored: only one sensor triggered.")
                # Wait for the doorway to clear so one slow chicken isn't counted twice
                while self._keep_counting() and (
                        pressed(IR_SENSOR_PIN) or pressed(LIMIT_SWITCH_PIN)):
                    time.sleep(POLL_S)
            time.sleep(POLL_S)

    # --- Main loop ---
    def run_daytime(self):
        print("[SYSTEM] DAY")
        self.open_coop()
        self.count_chickens()

    def run_nighttime(self):
        print("[SYSTEM] NIGHT")
        self.close_coop()
        stop = threading.Event()
        watcher = threading.Thread(target=motion_handler, args=(stop,), daemon=True)
        watcher.start()
        while not self.is_daytime() and not self.shutdown.wait(0.5):
            pass
        stop.set()
        watcher.join()

    def run(self):
        threading.Thread(target=self.monitor_switches, daemon=True).start()
        threading.Thread(target=self.refresh_sun_times, daemon=True).start()
        while not self.shutdown.is_set():
            self.run_daytime() if self.is_daytime() else self.run_nighttime()


if __name__ == "__main__":
    coop = CoopSystem()
    try:
        coop.run()
    except KeyboardInterrupt:
        print("[SYSTEM] Shutting down.")
    finally:
        coop.shutdown.set()
        coop.actuator.stop()
        coop.stepper.power_off()
        GPIO.cleanup()
