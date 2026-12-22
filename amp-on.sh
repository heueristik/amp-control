#!/bin/sh
# Template: install.sh replaces the port. The sleep gives the amp time to wake before playback.
echo on > /run/amp-control-airplay
python3 -c 'import socket; socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"on", ("127.0.0.1", @HOOK_PORT@))'
sleep 2
