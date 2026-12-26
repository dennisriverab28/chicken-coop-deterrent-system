"""Flapping-wing deterrent: two servos swept together. Original motion by Saheel Faisal.

Needs the pigpio daemon (`sudo pigpiod`), like the sprayer.
"""
import math
import threading
import time

import pigpio

from config import WING_SERVO_PINS


def flap_wings(sweeps=2, stop_event=None):
    """Sweep the wings through `sweeps` full cycles. Returns False if unavailable."""
    stop_event = stop_event or threading.Event()
    pi = pigpio.pi()
    if not pi.connected:
        print("[WINGS] pigpio daemon not running, skipping.")
        return False
    print("[WINGS] Flapping.")
    try:
        for t in range(0, 360 * sweeps, 3):
            if stop_event.is_set():
                break
            angle = 90 + 90 * math.sin(math.radians(t))
            pulse_width = 500 + int((angle / 180.0) * 2000)
            for pin in WING_SERVO_PINS:
                pi.set_servo_pulsewidth(pin, pulse_width)
            time.sleep(0.01)
    finally:
        for pin in WING_SERVO_PINS:
            pi.set_servo_pulsewidth(pin, 0)
        pi.stop()
    return True


if __name__ == "__main__":
    flap_wings()
