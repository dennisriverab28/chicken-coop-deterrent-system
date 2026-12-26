import RPi.GPIO as GPIO
import time

from config import STEPPER_DIR_PIN as DIR_PIN
from config import STEPPER_POWER_PIN as RELAY_PIN
from config import STEPPER_STEP_PIN as STEP_PIN

STEP_DELAY = 0.001  # 1ms per pulse

class RelayStepperController:
    def __init__(self):
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(DIR_PIN, GPIO.OUT)
        GPIO.setup(STEP_PIN, GPIO.OUT)
        GPIO.setup(RELAY_PIN, GPIO.OUT, initial=GPIO.HIGH)  # Start with driver power off

    def power_on(self):
        GPIO.output(RELAY_PIN, GPIO.LOW)  # Active LOW relay
        print("[RELAY] Power ON to stepper driver.")

    def power_off(self):
        GPIO.output(RELAY_PIN, GPIO.HIGH)  # Deactivate
        print("[RELAY] Power OFF to stepper driver.")

    def rotate(self, direction="cw", duration=5):
        if direction == "cw":
            GPIO.output(DIR_PIN, GPIO.HIGH)
            print("[STEPPER] Rotating CLOCKWISE.")
        else:
            GPIO.output(DIR_PIN, GPIO.LOW)
            print("[STEPPER] Rotating COUNTERCLOCKWISE.")

        start_time = time.time()
        while time.time() - start_time < duration:
            GPIO.output(STEP_PIN, GPIO.HIGH)
            time.sleep(STEP_DELAY)
            GPIO.output(STEP_PIN, GPIO.LOW)
            time.sleep(STEP_DELAY)

    def cleanup(self):
        self.power_off()
        GPIO.cleanup()
        print("[CLEANUP] GPIO cleaned up.")
