"""Fake Raspberry Pi hardware so the coop logic can be tested on any computer."""
import os
import sys
import types

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

levels, writes, servo = {}, [], []

gpio = types.ModuleType("RPi.GPIO")
gpio.BCM = gpio.OUT = gpio.IN = gpio.PUD_UP = 0
gpio.LOW, gpio.HIGH = 0, 1
gpio.setmode = gpio.setwarnings = gpio.cleanup = lambda *a: None


def _setup(pin, mode, initial=None, pull_up_down=None):
    if initial is not None:
        levels[pin] = initial


def _output(pin, value):
    levels[pin] = value
    writes.append((pin, value))


gpio.setup, gpio.output = _setup, _output
gpio.input = lambda pin: levels.get(pin, 1)

rpi = types.ModuleType("RPi")
rpi.GPIO = gpio


class FakePi:
    connected = True

    def set_servo_pulsewidth(self, pin, width):
        servo.append((pin, width))

    def stop(self):
        pass


pigpio = types.ModuleType("pigpio")
pigpio.pi = FakePi

pygame = types.ModuleType("pygame")
pygame.error = type("error", (Exception,), {})
pygame.mixer = types.SimpleNamespace(
    get_init=lambda: True,
    init=lambda: None,
    music=types.SimpleNamespace(load=lambda f: None, play=lambda: None,
                                stop=lambda: None, get_busy=lambda: False))

sys.modules.update({"RPi": rpi, "RPi.GPIO": gpio, "pigpio": pigpio, "pygame": pygame})


@pytest.fixture(autouse=True)
def hardware(tmp_path, monkeypatch):
    """Fresh pins, a temporary database, no network and no long waits for every test."""
    import config
    import event_logger
    import main_system
    import requests

    levels.clear()
    writes.clear()
    servo.clear()
    levels[config.PIR_PIN] = 0
    levels[config.LIGHT_PIN] = 1
    monkeypatch.setattr(event_logger, "DB_PATH", str(tmp_path / "log.db"))
    monkeypatch.setattr(main_system, "ACTUATOR_TRAVEL_S", 0.01)
    monkeypatch.setattr(main_system, "STEPPER_RUN_S", 0.01)
    monkeypatch.setattr(main_system, "COMBO_WINDOW_S", 0.3)

    def offline(*args, **kwargs):
        raise requests.exceptions.ConnectionError("offline")

    monkeypatch.setattr(requests, "get", offline)
    return types.SimpleNamespace(levels=levels, writes=writes, servo=servo)
