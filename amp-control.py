#!/usr/bin/env python3
"""Switch the amp's 12 V trigger relay from AirPlay activity."""

import os
import socket
import subprocess
import sys
import time

AIRPLAY_STATE_FILE = "/run/amp-control-airplay"  # written by the hooks


def setting(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Setting {name} is missing: set it in .env (see env.example)")
    return value


RELAY_GPIO = setting("RELAY_GPIO")
OFF_DELAY = int(setting("OFF_DELAY"))
HOOK_PORT = int(setting("HOOK_PORT"))


def main():
    hooks = open_hook_socket()

    airplay_active = saved_airplay_state()
    amp_on = airplay_active
    last_active = 0

    log(f"AirPlay: {'active' if airplay_active else 'inactive'}")
    switch_relay(amp_on)

    while True:
        try:
            playing = hooks.recv(4096).strip() == b"on"
        except TimeoutError:
            playing = airplay_active
        now = time.monotonic()

        if playing != airplay_active:
            airplay_active = playing
            log(f"AirPlay: {'active' if playing else 'inactive'}")

        if airplay_active:
            last_active = now
        want_on = airplay_active or (amp_on and now - last_active < OFF_DELAY)
        if want_on != amp_on:
            switch_relay(want_on)
            amp_on = want_on


def saved_airplay_state():
    """Return whether AirPlay was active at the last hook call since boot."""
    try:
        with open(AIRPLAY_STATE_FILE) as state_file:
            return state_file.read().strip() == "on"
    except FileNotFoundError:
        return False


def switch_relay(on):
    level = "dh" if on else "dl"
    subprocess.run(["pinctrl", "set", RELAY_GPIO, "op", level], check=True)
    log(f"Amp trigger: {'on' if on else 'off'}")


def open_hook_socket():
    hooks = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    hooks.bind(("127.0.0.1", HOOK_PORT))
    hooks.settimeout(1)  # the main loop must also run without a packet, for the off delay
    return hooks


def log(message):
    print(message, flush=True)


if __name__ == "__main__":
    main()
