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


def log(message):
    print(message, flush=True)


def tv_state():
    """Return "on", "standby", or "off" (no usable answer)."""
    try:
        with urllib.request.urlopen(f"http://{TV_IP}:8001/api/v2/", timeout=3) as r:
            state = json.load(r)["device"].get("PowerState")
    except Exception:
        return "off"
    return "on" if state == "on" else "standby"


def relay(on):
    subprocess.run(["pinctrl", "set", RELAY_GPIO, "op", "dh" if on else "dl"], check=True)
    log(f"Amp trigger: {'on' if on else 'off'}")


def open_ssdp():
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    probe.connect((TV_IP, 9))
    local_ip = probe.getsockname()[0]
    probe.close()

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("", 1900))
    s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP,
                 socket.inet_aton("239.255.255.250") + socket.inet_aton(local_ip))
    return s


def main():
    ssdp = open_ssdp()
    hooks = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    hooks.bind(("127.0.0.1", HOOK_PORT))

    airplay = amp = False
    tv = None
    last_active = next_poll = 0
    pending = []
    relay(False)
    log("AirPlay: inactive")

    while True:
        ready = select.select([ssdp, hooks], [], [], 1)[0]
        now = time.monotonic()

        for s in ready:
            data, addr = s.recvfrom(4096)
            if s is hooks:
                active = data.strip() == b"on"
                if active != airplay:
                    airplay = active
                    log(f"AirPlay: {'active' if airplay else 'inactive'}")
            elif addr[0] == TV_IP and not pending:
                # The TV announced something: check now-ish, and again a bit later
                pending = [now + 2, now + 15]

        if now >= next_poll or (pending and now >= pending[0]):
            pending = [t for t in pending if t > now]
            state = tv_state()
            if state != tv:
                tv = state
                log(f"TV: {tv}")
            next_poll = now + (POLL_ON if tv == "on" else POLL_OFF)

        busy = airplay or tv == "on"
        if busy:
            last_active = now
        want = busy or (amp and now - last_active < OFF_DELAY)
        if want != amp:
            relay(want)
            amp = want


if __name__ == "__main__":
    main()
