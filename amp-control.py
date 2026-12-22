#!/usr/bin/env python3
"""Switch the amp's 12 V trigger relay from AirPlay activity and TV power state."""

import json
import os
import select
import socket
import subprocess
import sys
import time
import urllib.request

AIRPLAY_STATE_FILE = "/run/amp-control-airplay"  # written by the hooks
SSDP_GROUP = "239.255.255.250"
SSDP_PORT = 1900
# Seconds after a TV announcement: the TV can need a moment to report its new state
TV_CHECK_DELAYS = (2, 15)


def setting(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Setting {name} is missing: set it in .env (see env.example)")
    return value


TV_IP = setting("TV_IP")
RELAY_GPIO = setting("RELAY_GPIO")
OFF_DELAY = int(setting("OFF_DELAY"))
POLL_ON = int(setting("POLL_ON"))
POLL_OFF = int(setting("POLL_OFF"))
HOOK_PORT = int(setting("HOOK_PORT"))


def main():
    ssdp = open_ssdp_socket()
    hooks = open_hook_socket()

    airplay_active = saved_airplay_state()
    tv = None
    amp_on = airplay_active
    last_active = 0
    next_poll = 0
    extra_checks = []  # times of the TV checks after an announcement, earliest first

    log(f"AirPlay: {'active' if airplay_active else 'inactive'}")
    switch_relay(amp_on)

    while True:
        readable, _, _ = select.select([ssdp, hooks], [], [], 1)
        now = time.monotonic()

        if hooks in readable:
            playing = hooks.recv(4096).strip() == b"on"
            if playing != airplay_active:
                airplay_active = playing
                log(f"AirPlay: {'active' if playing else 'inactive'}")

        if ssdp in readable:
            sender_ip = ssdp.recvfrom(4096)[1][0]
            if sender_ip == TV_IP and not extra_checks:
                extra_checks = [now + delay for delay in TV_CHECK_DELAYS]

        if now >= next_poll or (extra_checks and now >= extra_checks[0]):
            extra_checks = [check for check in extra_checks if check > now]
            state = tv_state()
            if state != tv:
                tv = state
                log(f"TV: {tv}")
            next_poll = now + (POLL_ON if tv == "on" else POLL_OFF)

        active = airplay_active or tv == "on"
        if active:
            last_active = now
        want_on = active or (amp_on and now - last_active < OFF_DELAY)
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


def tv_state():
    """Return "on", "standby", or "off" (no usable answer)."""
    try:
        with urllib.request.urlopen(f"http://{TV_IP}:8001/api/v2/", timeout=3) as reply:
            power_state = json.load(reply)["device"].get("PowerState")
    except Exception:  # noqa: BLE001 - any failed check counts as "off"
        return "off"
    return "on" if power_state == "on" else "standby"


def switch_relay(on):
    level = "dh" if on else "dl"
    subprocess.run(["pinctrl", "set", RELAY_GPIO, "op", level], check=True)
    log(f"Amp trigger: {'on' if on else 'off'}")


def open_ssdp_socket():
    """Receive the SSDP multicast on the network interface that reaches the TV."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect((TV_IP, 9))
        local_ip = probe.getsockname()[0]

    ssdp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ssdp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    ssdp.bind(("", SSDP_PORT))
    membership = socket.inet_aton(SSDP_GROUP) + socket.inet_aton(local_ip)
    ssdp.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, membership)
    return ssdp


def open_hook_socket():
    hooks = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    hooks.bind(("127.0.0.1", HOOK_PORT))
    return hooks


def log(message):
    print(message, flush=True)


if __name__ == "__main__":
    main()
