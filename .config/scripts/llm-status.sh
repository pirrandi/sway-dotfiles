#!/bin/bash
# Waybar module: GPU usage + LM Studio loaded model + live tokens/s.
# Runs on every waybar poll, so keep forks to a minimum.

LOG_DIR="$HOME/.lmstudio/server-logs"
LMS="$HOME/.lmstudio/bin/lms"
# A tg sample older than this many seconds means generation has stopped.
FRESH_SECS=4

json_escape() {
    local s=${1//\\/\\\\}
    s=${s//\"/\\\"}
    printf '%s' "${s//$'\n'/\\n}"
}

# Pango markup escape for text that comes from LM Studio.
markup_escape() {
    # Quoted replacements: bash 5.2 expands a bare & to the matched text.
    local s=${1//&/'&amp;'}
    s=${s//</'&lt;'}
    printf '%s' "${s//>/'&gt;'}"
}

IFS=', ' read -r vram_used vram_total gpu_util < <(
    nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu \
        --format=csv,noheader,nounits 2>/dev/null
)
[[ $vram_used =~ ^[0-9]+$ ]] || { echo '{"text":"gpu n/d","class":"error"}'; exit 0; }

# Colour ramps with VRAM pressure: untouched below 50%, then grey -> amber
# (75%) -> red (95%+). Same palette as the battery/temperature states.
read -r vram pct color < <(awk -v u="$vram_used" -v t="$vram_total" '
    function mix(a, b, f,   i, out) {
        for (i = 0; i < 3; i++)
            out = out sprintf("%02x", strtonum("0x" substr(a, 2 + i*2, 2)) * (1-f) \
                                    + strtonum("0x" substr(b, 2 + i*2, 2)) * f)
        return "#" out
    }
    BEGIN {
        p = u / t * 100
        if      (p < 50) c = "-"
        else if (p < 75) c = mix("#aaaaaa", "#cc9900", (p - 50) / 25)
        else if (p < 95) c = mix("#cc9900", "#cc3333", (p - 75) / 20)
        else             c = "#cc3333"
        printf "%.1f/%.0fG %d %s\n", u/1024, t/1024, p, c
    }')

gpu_part="gpu $vram ${gpu_util}%"
if [ "$color" = "-" ]; then
    text=$gpu_part
else
    text="<span color='$color'>$gpu_part</span>"
fi
tooltip="VRAM: ${vram_used}/${vram_total} MiB (${pct}%)"$'\n'"GPU: ${gpu_util}%"
class="idle"

# Only query lms when the app is already running: lms can boot the daemon
# on its own otherwise, and the bar must never launch LM Studio.
if pgrep -x lm-studio >/dev/null; then
    models=$("$LMS" ps --json 2>/dev/null |
        jq -r '.[] | "\(.identifier)\t\(.quantization.name // "?")\t\(.contextLength)\t\(.status)"' 2>/dev/null)

    if [ -n "$models" ]; then
        class="loaded"
        first=${models%%$'\n'*}
        text+=" · $(markup_escape "${first%%$'\t'*}")"
        while IFS=$'\t' read -r id quant ctx status; do
            tooltip+=$'\n\n'"$(markup_escape "$id")"$'\n'"  $(markup_escape "$quant") · ctx ${ctx} · $(markup_escape "$status")"
        done <<<"$models"

        # Newest log file holds the llama-server timing lines.
        log=$(ls -t "$LOG_DIR"/*/*.log 2>/dev/null | head -n1)
        if [ -n "$log" ]; then
            line=$(tail -n 200 "$log" | rg -a -F 'tg = ' | tail -n1)
            if [[ $line =~ ^\[([0-9-]+\ [0-9:]+)\].*tg\ =\ +([0-9.]+) ]]; then
                age=$(( $(date +%s) - $(date -d "${BASH_REMATCH[1]}" +%s) ))
                if [ "$age" -le "$FRESH_SECS" ]; then
                    tps=${BASH_REMATCH[2]%.*}
                    text+=" · ${tps}t/s"
                    tooltip+=$'\n\n'"Generating: ${BASH_REMATCH[2]} t/s"
                    class="generating"
                fi
            fi
        fi
    fi
fi

printf '{"text":"%s","tooltip":"%s","class":"%s"}\n' \
    "$(json_escape "$text")" "$(json_escape "$tooltip")" "$class"
