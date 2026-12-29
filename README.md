# amp-control

Switches the 12 V trigger input of an Atoll MA100 amplifier with a relay on a Raspberry Pi 4. The amp turns on when AirPlay (Shairport Sync) plays. It turns off a set time after playback stops.

## Requirements

- Raspberry Pi OS with Python 3 and `pinctrl` (both are normally preinstalled).
- No Python packages and no virtual environment: the script uses only the standard library.

## Install on the Pi

```bash
gh repo clone heueristik/amp-control
cd amp-control
cp env.example .env
./install.sh
```

`install.sh` creates the systemd service `amp-control` for the current user and this directory. It replaces an existing service with the same name. It also installs the Shairport Sync hooks `amp-on.sh` and `amp-off.sh` in `/usr/local/bin`.

To update, run `git pull && ./install.sh`. After a change in `.env`, run `./install.sh` again. To read the log, run `journalctl -u amp-control -f`.

## Settings

All settings are in `.env`, which git ignores. [env.example](env.example) describes each one. All are required.

## Shairport Sync

Add the content of [shairport-sync.conf.snippet](shairport-sync.conf.snippet) to `/etc/shairport-sync.conf`. The default file already has a `sessioncontrol` section: put the four settings inside it, because a second section is an error. Then restart the receiver:

```bash
sudo systemctl restart shairport-sync
```

The hooks send the text `on` or `off` as a UDP packet to `127.0.0.1`, port `HOOK_PORT`. They run when playback starts and stops, not when a device connects. They also save the state in `/run/amp-control-airplay`, so that a restart of the service during playback does not lose it. To switch the amp without AirPlay, for example for a movie over the optical input, run these scripts by hand. After `amp-off.sh`, the amp stays on for `OFF_DELAY`:

```bash
amp-on.sh
amp-off.sh
```

## Wiring

Never connect 12 V to a Pi pin. Unplug the 12 V adapter before you change the wiring.

| From | To |
| --- | --- |
| Pi pin 2 (5 V) | Relay DC+ |
| Pi pin 6 (GND) | Relay DC- |
| Pi pin 11 (GPIO 17) | Relay IN |
| 12 V adapter plus (plain black wire) | Relay COM |
| Relay NO | Tip of the amp trigger plug |
| 12 V adapter minus (black and white wire) | Sleeve of the amp trigger plug |

Set the relay jumper to H (active high) and leave NC empty. Set the ON/SLEEP switch of the amp to 0. The enclosure and the assembly steps are in the [3D design](https://claude.ai/artifact/JtWFhrJqy7B7Rb9wG6349L).
