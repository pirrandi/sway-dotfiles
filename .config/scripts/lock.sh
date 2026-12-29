#!/bin/bash
# Lock with the active theme's colors on top of ~/.config/swaylock/config.
# If the themed call fails for any reason, lock anyway with the plain config.
COLORS="${XDG_CONFIG_HOME:-$HOME/.config}/themes/current/swaylock.conf"

args=()
[ -r "$COLORS" ] && mapfile -t args < <(sed -n 's/^[a-z]/--&/p' "$COLORS")
swaylock "${args[@]}" || swaylock
