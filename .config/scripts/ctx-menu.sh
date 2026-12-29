#!/bin/bash
CTX_FILE="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/sway-ctx"
CONTEXTS_FILE=$HOME/.config/scripts/contexts.txt
BINDS_FILE=$HOME/.config/sway/config.d/ctx-binds.conf

if [ ! -f "$CONTEXTS_FILE" ]; then
    echo -e "personal\nwork" > "$CONTEXTS_FILE"
fi

generate_binds() {
    echo "# Contextos - generado automáticamente" > "$BINDS_FILE"
    local i=1
    while IFS= read -r ctx; do
        echo "#? Cambiar al contexto ${ctx}" >> "$BINDS_FILE"
        echo "bindsym \$mod+F${i} exec ~/.config/scripts/ctx-switch.sh ${ctx}" >> "$BINDS_FILE"
        i=$((i+1))
    done < "$CONTEXTS_FILE"
    [ "$1" = "--no-reload" ] || swaymsg reload
}

# Used by install.sh: write the $mod+F<n> context binds without opening the menu
if [ "$1" = "--gen-binds" ]; then
    generate_binds --no-reload
    exit 0
fi

CONTEXTS=$(cat "$CONTEXTS_FILE")

WS_OPTIONS=""
while IFS= read -r ctx; do
    for i in $(seq -w 1 10); do
        WS_OPTIONS+="󰖲  Ir a ${ctx}:${i}\n"
    done
done <<< "$CONTEXTS"

MOVE_OPTIONS=""
while IFS= read -r ctx; do
    for i in $(seq -w 1 10); do
        MOVE_OPTIONS+="󰆾  Mover ventana a ${ctx}:${i}\n"
    done
done <<< "$CONTEXTS"

OPTION=$(echo -e "${WS_OPTIONS}${MOVE_OPTIONS}󰐕  Nuevo contexto..." | wofi --show dmenu --prompt "Contextos:" --width 350 --height 500)

case "$OPTION" in
    *"Ir a "*)
        WS=$(echo "$OPTION" | grep -oP '[a-zA-Z]+:\d+')
        "$HOME/.config/scripts/ctx-switch.sh" "${WS%%:*}" "${WS#*:}"
        ;;
    *"Mover ventana a "*)
        WS=$(echo "$OPTION" | grep -oP '[a-zA-Z]+:\d+')
        swaymsg "move container to workspace $WS"
        notify-send "Movido" "📁 $WS" -t 1500
        ;;
    *"Nuevo contexto"*)
        NEW_CTX=$(echo "" | wofi --show dmenu --prompt "Nombre del contexto:")
        # Letters only: the name ends up in sway commands and generated binds,
        # and "Ir a" parses it back with [a-zA-Z]+
        if [ -n "$NEW_CTX" ] && [[ ! "$NEW_CTX" =~ ^[a-zA-Z]+$ ]]; then
            notify-send "Contexto inválido" "Usa solo letras (a-z, A-Z)" -t 2500
        elif [ -n "$NEW_CTX" ] && grep -qx "$NEW_CTX" "$CONTEXTS_FILE"; then
            notify-send "Contexto existente" "$NEW_CTX ya existe" -t 2500
        elif [ -n "$NEW_CTX" ]; then
            echo "$NEW_CTX" >> "$CONTEXTS_FILE"
            echo "$NEW_CTX" > "$CTX_FILE"
            generate_binds
            swaymsg "workspace ${NEW_CTX}:01"
            pkill -RTMIN+1 waybar
            notify-send "Contexto creado" "📁 ${NEW_CTX} → F$(grep -nx "$NEW_CTX" "$CONTEXTS_FILE" | cut -d: -f1)" -t 2000
        fi
        ;;
esac

[ ! -f "$BINDS_FILE" ] && generate_binds
