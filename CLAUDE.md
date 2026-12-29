# Project context

A Raspberry Pi is the AirPlay 2 receiver for an Atoll MA100 power amp. `amp-control.py` switches the 12 V trigger of the amp from AirPlay and Samsung TV state. See `README.md` for the wiring and the installation.

## Setup

- Raspberry Pi 4 Model B Rev 1.1, hostname and user `plant-bot`.
- Shairport Sync 5.9 (AirPlay 2) with NQPTP built from source, because no apt package exists.
- An Audioengine D1 (USB DAC, ALSA card `D1`) connects the Pi to the amp. Its volume knob sets the maximum level, because the amp has no volume control.
- `/etc/shairport-sync.conf` sets `output_device = "hw:D1"` and `mixer_control_name = "PCM"`. For the headphone jack of the Pi, use `hw:Headphones` with the same mixer name.
- MA100 trigger jack: tip is +12 V, ring is not connected, sleeve is GND. The amp draws about 8 W or more when on and idle, and 0 W when off.

## Design

- The Shairport Sync hooks send `on` and `off` over UDP to `127.0.0.1`, port `HOOK_PORT`. They also write the state to `/run/amp-control-airplay`, which the script reads when it starts.
- An SSDP packet from the TV triggers a check of its REST API, `http://TV_IP:8001/api/v2/`. A periodic check covers missed packets.
- State changes go to the journal.
