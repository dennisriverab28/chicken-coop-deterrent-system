"""Linear actuator control through two polarity relays."""
import RPi.GPIO as GPIO

from config import RELAY_1_PIN, RELAY_2_PIN


class PolarityRelayController:
    """The actuator moves when both relays are at the same level and stops when they differ."""

    def __init__(self):
        GPIO.setmode(GPIO.BCM)
        # Start in the stopped state so the door can't twitch at power-up
        GPIO.setup(RELAY_1_PIN, GPIO.OUT, initial=GPIO.HIGH)
        GPIO.setup(RELAY_2_PIN, GPIO.OUT, initial=GPIO.LOW)
        print("[RELAY] Actuator ready (stopped).")

    def extend(self):
        GPIO.output(RELAY_1_PIN, GPIO.HIGH)
        GPIO.output(RELAY_2_PIN, GPIO.HIGH)
        print("[RELAY] EXTEND (both HIGH)")

    def retract(self):
        GPIO.output(RELAY_1_PIN, GPIO.LOW)
        GPIO.output(RELAY_2_PIN, GPIO.LOW)
        print("[RELAY] RETRACT (both LOW)")

    def stop(self):
        GPIO.output(RELAY_1_PIN, GPIO.HIGH)
        GPIO.output(RELAY_2_PIN, GPIO.LOW)
        print("[RELAY] STOPPED (levels differ)")

    def cleanup(self):
        self.stop()
        GPIO.cleanup()
