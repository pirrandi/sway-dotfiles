#!/bin/sh
# Pinta la barra de estado en rojo cuando la sesión viene de una conexión SSH.
# Se ejecuta desde los hooks client-attached y session-created de tmux.
# Nunca debe fallar: cualquier error se ignora y se sale con 0.

session="$1"
[ -n "$session" ] || exit 0

case "$(tmux show-environment -t "=$session" SSH_CONNECTION 2>/dev/null)" in
  SSH_CONNECTION=*)
    bg=$(tmux show-options -gqv @ssh_bg 2>/dev/null)
    fg=$(tmux show-options -gqv @ssh_fg 2>/dev/null)
    bg=${bg:-#2a0f1c} fg=${fg:-#ee5396}
    tmux set-option -t "=${session}:" status-style "bg=$bg,fg=$fg" 2>/dev/null
    tmux set-option -t "=${session}:" status-right "#[fg=$fg,bold] 󰣀 SSH #[fg=$fg] 󰒋 #h #[fg=$fg,bold] 󰥔 %H:%M " 2>/dev/null
    ;;
  *)
    tmux set-option -t "=${session}:" -u status-style 2>/dev/null
    tmux set-option -t "=${session}:" -u status-right 2>/dev/null
    ;;
esac

exit 0
