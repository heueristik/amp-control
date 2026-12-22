#!/bin/sh
# Install or update the systemd service and the Shairport Sync hooks for this clone.
# Run as the user that the service runs as.
set -eu

fail() {
    echo "$1" >&2
    exit 1
}

# Fill in the template $1 and install it as $2 with the file mode $3.
install_template() {
    sed -e "s|@USER@|$user|" -e "s|@DIRECTORY@|$directory|" -e "s|@HOOK_PORT@|$hook_port|" "$1" |
        sudo tee "$2" >/dev/null
    sudo chmod "$3" "$2"
}

cd "$(dirname "$0")"
directory=$(pwd)
user=$(id -un)

[ "$user" != root ] || fail "Run install.sh without sudo: it asks for sudo when needed."
[ -f .env ] || fail "$directory/.env is missing: copy env.example to .env and set TV_IP."
command -v pinctrl >/dev/null || fail "pinctrl is missing: install the package raspi-utils."

hook_port=$(sed -n 's/^HOOK_PORT=//p' .env)
[ -n "$hook_port" ] || fail "HOOK_PORT is missing in $directory/.env."

install_template amp-control.service /etc/systemd/system/amp-control.service 644
install_template amp-control.tmpfiles.conf /etc/tmpfiles.d/amp-control.conf 644
install_template amp-on.sh /usr/local/bin/amp-on.sh 755
install_template amp-off.sh /usr/local/bin/amp-off.sh 755

sudo systemd-tmpfiles --create /etc/tmpfiles.d/amp-control.conf
sudo systemctl daemon-reload
sudo systemctl enable amp-control
sudo systemctl restart amp-control
systemctl --no-pager status amp-control
