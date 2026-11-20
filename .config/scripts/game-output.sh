#!/usr/bin/env bash
# Pick the monitor games should use and make it the XWayland primary, so
# Proton/Wine games treat it as "display 1". Works with 1, 2 or 3+ outputs.
#
# Selection order:
#   1. $GAME_OUTPUT if set and connected (e.g. in ~/.config/environment.d/)
#   2. Landscape output with the highest refresh rate (ties: largest area)
#   3. Any active output with the highest refresh rate
#
# Also registers a runtime for_window rule that moves Steam games there.
set -euo pipefail

outputs=$(swaymsg -t get_outputs -r)

pick=""
if [[ -n "${GAME_OUTPUT:-}" ]]; then
  pick=$(jq -r --arg o "$GAME_OUTPUT" '.[] | select(.active and .name == $o) | .name' <<<"$outputs")
fi

if [[ -z "$pick" ]]; then
  pick=$(jq -r '
    [.[] | select(.active)]
    | sort_by([(.rect.width >= .rect.height), .current_mode.refresh, (.rect.width * .rect.height)])
    | last | .name // empty' <<<"$outputs")
fi

[[ -z "$pick" ]] && exit 0

# Xwayland may still be starting on a fresh session; retry briefly.
for _ in 1 2 3 4 5; do
  xrandr --output "$pick" --primary 2>/dev/null && break
  sleep 1
done

swaymsg "for_window [class=\"^steam_app_\"] move container to output $pick" >/dev/null
swaymsg "for_window [app_id=\"^steam_app_\"] move container to output $pick" >/dev/null
