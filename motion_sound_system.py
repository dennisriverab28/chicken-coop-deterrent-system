"""Predator deterrents: light, sound, water spray and wings, triggered by the PIR sensor."""
import os
import random
import threading
import time

import pygame
import RPi.GPIO as GPIO

import sprayer
import wing_deterrent
from config import (LIGHT_PIN, MOTION_COOLDOWN_S, PIR_PIN, SPRAYER_ENABLED,
                    WINGS_ENABLED)
from event_logger import MOTION_EVENT, log_event

SOUND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
sound_files = sorted(f for f in os.listdir(SOUND_DIR) if f.endswith(".mp3"))

GPIO.setmode(GPIO.BCM)
GPIO.setup(PIR_PIN, GPIO.IN)
GPIO.setup(LIGHT_PIN, GPIO.OUT, initial=GPIO.HIGH)  # Active LOW, so start with it off

previous_sound = None


def play_random_sound(stop_event=None):
    """Play one random clip, never the same one twice in a row."""
    global previous_sound
    stop_event = stop_event or threading.Event()
    sound = random.choice([s for s in sound_files if s != previous_sound])
    previous_sound = sound
    print(f"[SOUND] Playing: {sound}")
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(os.path.join(SOUND_DIR, sound))
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            if stop_event.wait(0.1):
                pygame.mixer.music.stop()
                break
    except pygame.error as e:
        print(f"[ERROR] Sound failed: {e}")


def flash_light(times=5, delay=0.3, stop_event=None):
    stop_event = stop_event or threading.Event()
    try:
        for _ in range(times):
            if stop_event.is_set():
                break
            GPIO.output(LIGHT_PIN, GPIO.LOW)
            time.sleep(delay)
            GPIO.output(LIGHT_PIN, GPIO.HIGH)
            time.sleep(delay)
    finally:
        GPIO.output(LIGHT_PIN, GPIO.HIGH)


def run_deterrents(stop_event=None):
    """Run each deterrent in turn, which also keeps peak current down."""
    stop_event = stop_event or threading.Event()
    flash_light(stop_event=stop_event)
    play_random_sound(stop_event)
    if SPRAYER_ENABLED:
        sprayer.spray_water(stop_event=stop_event)
    if WINGS_ENABLED:
        wing_deterrent.flap_wings(stop_event=stop_event)


def motion_handler(stop_event=None):
    """Watch the PIR sensor until `stop_event` is set."""
    stop_event = stop_event or threading.Event()
    print("[MOTION] Watching for predators.")
    while not stop_event.is_set():
        if GPIO.input(PIR_PIN):
            print("[MOTION] Motion detected!")
            log_event(MOTION_EVENT)
            run_deterrents(stop_event)
            stop_event.wait(MOTION_COOLDOWN_S)
        stop_event.wait(0.1)
    print("[MOTION] Stopped.")
