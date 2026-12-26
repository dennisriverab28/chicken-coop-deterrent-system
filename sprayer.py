"""Water sprayer: a servo pulls a string that squeezes a spray bottle's trigger.

Needs the pigpio daemon (`sudo pigpiod`). If it isn't running, spraying is skipped
so the other deterrents still work.
"""
import threading
import time

import pigpio

from config import SPRAYER_SERVO_PIN

PULL_US = 2000      # Servo position that squeezes the trigger
RELEASE_US = 1000   # Servo position that releases it

_pi = None


def _connect():
    global _pi
    if _pi is None or not _pi.connected:
        _pi = pigpio.pi()
    return _pi if _pi.connected else None


def spray_water(times=5, stop_event=None):
    """Squeeze the trigger `times` times. Returns False if the servo is unavailable."""
    stop_event = stop_event or threading.Event()
    pi = _connect()
    if pi is None:
        print("[SPRAYER] pigpio daemon not running, skipping.")
        return False
    print("[SPRAYER] Spraying.")
    try:
        for _ in range(times):
            if stop_event.is_set():
                break
            pi.set_servo_pulsewidth(SPRAYER_SERVO_PIN, PULL_US)
            time.sleep(0.5)
            pi.set_servo_pulsewidth(SPRAYER_SERVO_PIN, RELEASE_US)
            time.sleep(0.5)
    finally:
        pi.set_servo_pulsewidth(SPRAYER_SERVO_PIN, 0)
    return True


def cleanup():
    global _pi
    if _pi is not None:
        _pi.stop()
        _pi = None
