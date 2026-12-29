# Zsh, fzf and Powerlevel10k colors from the active desktop theme (appearance.py).
# Sourced by .zshrc after the plugins and before .p10k.zsh, which reads $THEME too.
# Open shells pick up a theme change before drawing their next prompt.

zmodload -F zsh/stat b:zstat
autoload -Uz add-zsh-hook

typeset -g _theme_palette="${XDG_CONFIG_HOME:-$HOME/.config}/themes/current/shell-palette.zsh"
typeset -g _theme_loaded=""
typeset -gA ZSH_HIGHLIGHT_STYLES

# Loads the palette if it changed since the last call; fails if there is nothing new.
_theme_load() {
  local -A info
  zstat -H info -- $_theme_palette 2>/dev/null || return 1
  local version="$info[mtime]:$info[inode]"
  [[ $version != $_theme_loaded ]] || return 1
  source $_theme_palette
  _theme_loaded=$version

  # Completion menu: the selection needs decimal RGB
  local s=${THEME[surface]#\#}
  local selection="48;2;$((16#${s[1,2]}));$((16#${s[3,4]}));$((16#${s[5,6]}));1"
  zstyle ':completion:*' list-colors ${(s.:.)LS_COLORS} "ma=$selection"
  zstyle ':completion:*:descriptions' format "%F{$THEME[blue]}-- %d --%f"
  zstyle ':completion:*:warnings' format "%F{$THEME[red]}-- no matches --%f"

  ZSH_HIGHLIGHT_STYLES+=(
    unknown-token                 "fg=$THEME[red]"
    command                       "fg=$THEME[green]"
    builtin                       "fg=$THEME[green]"
    alias                         "fg=$THEME[green]"
    function                      "fg=$THEME[green]"
    precommand                    "fg=$THEME[green],italic"
    reserved-word                 "fg=$THEME[magenta]"
    commandseparator              "fg=$THEME[magenta]"
    path                          "fg=$THEME[blue],underline"
    globbing                      "fg=$THEME[cyan]"
    single-hyphen-option          "fg=$THEME[accent3]"
    double-hyphen-option          "fg=$THEME[accent3]"
    single-quoted-argument        "fg=$THEME[accent2]"
    double-quoted-argument        "fg=$THEME[accent2]"
    dollar-double-quoted-argument "fg=$THEME[cyan]"
    redirection                   "fg=$THEME[magenta]"
    comment                       "fg=$THEME[muted]"
  )
  typeset -g HISTORY_SUBSTRING_SEARCH_HIGHLIGHT_FOUND="bg=$THEME[surface],fg=$THEME[fg],bold"
  typeset -g HISTORY_SUBSTRING_SEARCH_HIGHLIGHT_NOT_FOUND="fg=$THEME[red],bold"
  typeset -g ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE="fg=$THEME[dim]"

  export FZF_DEFAULT_OPTS="$FZF_BASE_OPTS \
  --color=bg:-1,bg+:$THEME[surface],fg:$THEME[subtle],fg+:$THEME[fg],hl:$THEME[blue],hl+:$THEME[bright_blue] \
  --color=border:$THEME[border],prompt:$THEME[magenta],pointer:$THEME[accent2],marker:$THEME[green] \
  --color=spinner:$THEME[accent3],info:$THEME[muted],header:$THEME[muted]"
}

_theme_precmd() {
  # .p10k.zsh reloads Powerlevel10k by itself
  _theme_load && [[ -r ~/.p10k.zsh ]] && source ~/.p10k.zsh
  return 0
}

_theme_load
add-zsh-hook precmd _theme_precmd
