import time
import RPi.GPIO as GPIO
from relay_polarity_control import PolarityRelayController
from relay_stepper_control import RelayStepperController
from motion_sound_system import flash_light, play_random_sound
from sprayer import spray_water
from wing_deterrent import flap_wings
from event_logger import log_event
from config import IR_SENSOR_PIN, LIMIT_SWITCH_PIN

# GPIO pin setup
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup(LIMIT_SWITCH_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(IR_SENSOR_PIN, GPIO.IN)

# Components
actuator = PolarityRelayController()
stepper = RelayStepperController()

# Counters
limit_count = 0
ir_count = 0
combo_count = 0

# Simulated Day/Night Flag
fake_daytime = True

def fake_check_sun_times():
    return "open" if fake_daytime else "close"

def test_limit_switch(timeout=10):
    global limit_count
    print(f"[TEST] Waiting for limit switch press (Timeout {timeout} seconds)...")
    start_time = time.time()
    while time.time() - start_time < timeout:
        if GPIO.input(LIMIT_SWITCH_PIN) == GPIO.LOW:
            limit_count += 1
            print(f"[LIMIT] ✅ Switch pressed! Total: {limit_count}")
            log_event("Manual Limit Switch Triggered", f"Count: {limit_count}")
            time.sleep(1)
            return
        time.sleep(0.1)
    print("[LIMIT] ❌ No press detected during test period.")

def test_ir_sensor(timeout=10):
    global ir_count
    print(f"[TEST] Waiting for IR beam break (Timeout {timeout} seconds)...")
    start_time = time.time()
    while time.time() - start_time < timeout:
        if GPIO.input(IR_SENSOR_PIN) == GPIO.LOW:
            ir_count += 1
            print(f"[IR] ✅ Beam broken! Total: {ir_count}")
            log_event("Manual IR Triggered", f"Count: {ir_count}")
            time.sleep(1)
            return
        time.sleep(0.1)
    print("[IR] ❌ No beam break detected during test period.")

def test_combo_counter(timeout=5):
    global combo_count
    print(f"[COMBO TEST] Simulated time: {'DAY' if fake_daytime else 'NIGHT'}")

    if fake_check_sun_times() != "open":
        print("[COMBO] Skipping test: Only active during daytime simulation.")
        return

    print("[COMBO] Waiting for both IR and Limit Switch to trigger...")

    ir_triggered = False
    limit_triggered = False
    start_time = None

    if GPIO.input(IR_SENSOR_PIN) == GPIO.LOW:
        ir_triggered = True
        start_time = time.time()
        print("[COMBO] IR triggered first, waiting for Limit Switch...")
    elif GPIO.input(LIMIT_SWITCH_PIN) == GPIO.LOW:
        limit_triggered = True
        start_time = time.time()
        print("[COMBO] Limit Switch triggered first, waiting for IR...")

    if start_time:
        while time.time() - start_time < timeout:
            if not limit_triggered and GPIO.input(LIMIT_SWITCH_PIN) == GPIO.LOW:
                limit_triggered = True
                print("[COMBO] Limit Switch triggered!")

            if not ir_triggered and GPIO.input(IR_SENSOR_PIN) == GPIO.LOW:
                ir_triggered = True
                print("[COMBO] IR triggered!")

            if ir_triggered and limit_triggered:
                combo_count += 1
                print(f"[COMBO] ✅ Valid chicken detected! Total: {combo_count}")
                log_event("Manual Combo Count", f"Combo Count: {combo_count}")
                time.sleep(1)
                return

        print("[COMBO] ❌ Combo failed (only one sensor or timeout).")
        log_event("Manual Combo Count Failed", "False trigger or timeout")
    else:
        print("[COMBO] No sensor triggered to start combo.")

def manual_menu():
    global fake_daytime
    while True:
        print("\n=== MANUAL OVERRIDE MENU ===")
        print(f"Simulated Time: {'DAYTIME' if fake_daytime else 'NIGHTTIME'}")
        print("1. Extend Actuator (Close Coop)")
        print("2. Retract Actuator (Open Coop)")
        print("3. Stop Actuator")
        print("4. Stepper CW for 5 sec")
        print("5. Stepper CCW for 5 sec")
        print("6. Flash Light")
        print("7. Play Random Sound")
        print("8. Test Limit Switch Counter (10-sec timeout)")
        print("9. Test IR Break Beam Counter (10-sec timeout)")
        print("10. Test COMBO Counter (IR + Limit, 5-sec window)")
        print("11. Simulate Daytime")
        print("12. Simulate Nighttime")
        print("13. Spray Water")
        print("14. Flap Wings")
        print("0. Exit Manual Mode")
        choice = input("Select an option: ")

        if choice == "1":
            actuator.extend()
            print("[ACTUATOR] Extending for 5 seconds...")
            time.sleep(5)
            actuator.stop()
            log_event("Manual Extend", "Actuator Extended and Stopped")

        elif choice == "2":
            actuator.retract()
            print("[ACTUATOR] Retracting for 5 seconds...")
            time.sleep(5)
            actuator.stop()
            log_event("Manual Retract", "Actuator Retracted and Stopped")

        elif choice == "3":
            actuator.stop()
            log_event("Manual Stop", "Actuator Stopped")

        elif choice == "4":
            stepper.power_on()
            print("[STEPPER] Rotating CW for 5 seconds...")
            stepper.rotate("cw", 5)
            stepper.power_off()
            log_event("Manual Stepper", "CW")

        elif choice == "5":
            stepper.power_on()
            print("[STEPPER] Rotating CCW for 5 seconds...")
            stepper.rotate("ccw", 5)
            stepper.power_off()
            log_event("Manual Stepper", "CCW")

        elif choice == "6":
            flash_light()
            time.sleep(1)
            log_event("Manual Light Flash", "")

        elif choice == "7":
            play_random_sound()
            time.sleep(1)
            log_event("Manual Sound", "")

        elif choice == "8":
            test_limit_switch(timeout=10)

        elif choice == "9":
            test_ir_sensor(timeout=10)

        elif choice == "10":
            test_combo_counter(timeout=5)

        elif choice == "11":
            fake_daytime = True
            print("[SIMULATION] Set to DAYTIME mode.")

        elif choice == "12":
            fake_daytime = False
            print("[SIMULATION] Set to NIGHTTIME mode.")

        elif choice == "13":
            if spray_water():
                log_event("Manual Spray", "")

        elif choice == "14":
            if flap_wings():
                log_event("Manual Wings", "")

        elif choice == "0":
            print("Exiting manual override.")
            break

        else:
            print("Invalid option. Try again.")

if __name__ == "__main__":
    try:
        manual_menu()
    except KeyboardInterrupt:
        print("[EXIT] Manual override stopped by user.")
    finally:
        actuator.stop()
        stepper.power_off()
        GPIO.cleanup()
