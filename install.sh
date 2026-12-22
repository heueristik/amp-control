#!/bin/sh
# Install or update the systemd service for this clone. Run as the user that the service runs as.
set -eu

directory=$(cd "$(dirname "$0")" && pwd)

if [ "$(id -u)" -eq 0 ]; then
    echo "Run install.sh without sudo: it asks for sudo when needed." >&2
    exit 1
fi
if [ ! -f "$directory/.env" ]; then
    echo "$directory/.env is missing: copy env.example to .env and set TV_IP." >&2
    exit 1
fi
if ! command -v pinctrl >/dev/null; then
    echo "pinctrl is missing: install the package raspi-utils." >&2
    exit 1
fi

sed -e "s|@USER@|$(id -un)|" -e "s|@DIRECTORY@|$directory|" "$directory/amp-control.service" |
    sudo tee /etc/systemd/system/amp-control.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable amp-control
sudo systemctl restart amp-control
systemctl --no-pager status amp-control
