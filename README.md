# amp-control

Switches the 12 V trigger input of an amplifier with a relay on a Raspberry Pi. The amp turns on when AirPlay (Shairport Sync) plays or the Samsung TV is on. It turns off a set time after both are inactive.

## Requirements

- Raspberry Pi OS with Python 3 and `pinctrl` (both are normally preinstalled).
- No Python packages and no virtual environment: the script uses only the standard library.

## Install on the Pi

```bash
gh repo clone heueristik/amp-control
cd amp-control
cp env.example .env
nano .env        # set TV_IP
./install.sh
```

`install.sh` creates the systemd service `amp-control` for the current user and this directory. It replaces an existing service with the same name.

To update, run `git pull && ./install.sh`. After a change in `.env`, run `sudo systemctl restart amp-control`. To read the log, run `journalctl -u amp-control -f`.

## Settings

All settings are in `.env`, which git ignores. [env.example](env.example) describes each one. All are required.

## Shairport Sync

The Shairport Sync hooks must send the text `on` or `off` as a UDP packet to `127.0.0.1`, port `HOOK_PORT`. To test this without Shairport Sync, run in bash:

```bash
printf on > /dev/udp/127.0.0.1/5005
printf off > /dev/udp/127.0.0.1/5005
```

## Wiring

| From | To |
| --- | --- |
| Pi pin 2 (5 V) | Relay DC+ |
| Pi pin 6 (GND) | Relay DC- |
| Pi pin 11 (GPIO 17) | Relay IN |
| 12 V adapter plus | Relay COM |
| Relay NO | Tip of the amp trigger plug |
| 12 V adapter minus | Sleeve of the amp trigger plug |

Set the relay jumper to H (active high) and leave NC empty. The enclosure and the assembly steps are in the [3D design](https://claude.ai/artifact/JtWFhrJqy7B7Rb9wG6349L).
