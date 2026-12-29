#!/bin/bash
# (Re)start Waybar with the generated config. Runs on every sway (re)load and
# whenever appearance.py changes a bar; the lock serializes overlapping calls.
#
# The file name must not contain "waybar": keybindings run `pkill -RTMIN+1 waybar`,
# which would also match, and kill, this script halfway through a restart.
CURRENT="${XDG_CONFIG_HOME:-$HOME/.config}/themes/current"

exec 9>"${XDG_RUNTIME_DIR:-/tmp}/bar-launch.lock"
flock 9

if [ ! -f "$CURRENT/waybar.json" ] || [ ! -f "$CURRENT/waybar.css" ]; then
    # First run: sway has already read its config without the theme, so reload it
    # too. That queues one more launch, which waits for the lock.
    if ! "$(dirname "$0")/appearance.py" apply; then
        # Keep whatever bar is running instead of replacing it with a broken one
        notify-send -u critical "Barra" "No se pudo generar el tema; ejecuta appearance.py apply para ver el error"
        exit 1
    fi
fi

for i in {1..30}; do
    pgrep -x waybar >/dev/null || break
    # Ask first, insist after two seconds
    [ "$i" -lt 20 ] && pkill -x waybar || pkill -9 -x waybar
    sleep 0.1
done

# 9>&-: waybar must not inherit the lock
waybar -c "$CURRENT/waybar.json" -s "$CURRENT/waybar.css" 9>&- &

# Hold the lock until the new process is visible to the next call's pgrep
for _ in {1..20}; do
    pgrep -x waybar >/dev/null && break
    sleep 0.05
done
