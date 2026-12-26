"""All pins, timings and settings for the coop, in one place.

Pins use BCM numbering. Check them against your wiring before powering anything.
"""

# --- Sensors ---
PIR_PIN = 21                # Motion sensor
IR_SENSOR_PIN = 22          # Break-beam at the chicken door (LOW = beam broken)
LIMIT_SWITCH_PIN = 23       # Step plate at the chicken door (LOW = pressed)

# --- Physical control switches (LOW = pressed) ---
MODE_SWITCH_PIN = 13        # Toggles AUTO <-> MANUAL
DAY_NIGHT_SWITCH_PIN = 4    # Toggles DAY <-> NIGHT while in MANUAL

# --- Door ---
RELAY_1_PIN = 17            # Actuator polarity relay 1
RELAY_2_PIN = 27            # Actuator polarity relay 2
STEPPER_DIR_PIN = 5
STEPPER_STEP_PIN = 6
STEPPER_POWER_PIN = 18      # Relay that powers the stepper driver (active LOW)
ACTUATOR_TRAVEL_S = 15      # Seconds for a full actuator stroke
STEPPER_RUN_S = 5
DOOR_REVERSED = False       # Set True if the door opens when it should close

# --- Deterrents ---
LIGHT_PIN = 16              # Light relay (active LOW)
WING_SERVO_PINS = (25, 24)
# The original sprayer.py used GPIO 17, which is also actuator relay 1, so the two
# could not run together. GPIO 12 is free in this pin map. Move the wire to match.
SPRAYER_SERVO_PIN = 12

SPRAYER_ENABLED = True
WINGS_ENABLED = True
MOTION_COOLDOWN_S = 3

# --- Chicken counter ---
COMBO_WINDOW_S = 2          # Both sensors must trigger within this window

# --- Day / night schedule (Lubbock, TX) ---
LATITUDE = 33.5779
LONGITUDE = -101.8552
TIMEZONE = "America/Chicago"
DEFAULT_SUNRISE = "07:00"   # Used only if the sun-times API has never been reached
DEFAULT_SUNSET = "19:00"
SUN_RETRY_S = 300           # Wait between retries when the API is unreachable
