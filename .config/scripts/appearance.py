#!/usr/bin/env python3
"""Desktop appearance: themes, Waybar layout and shortcut list.

Renders themes/templates/* with the palette in themes/palettes/<theme>.toml into
themes/current/ (not versioned), then reloads whatever is running. Run it without
arguments for the wofi menu, or with --help for the command line.
"""

import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from contextlib import contextmanager
from pathlib import Path

HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
THEMES = CONFIG / "themes"
CURRENT = THEMES / "current"
SETTINGS = CURRENT / "settings.json"
SCRIPTS = CONFIG / "scripts"
BASE_WALLPAPER = HOME / "Pictures/wallpaper.jpg"
CUSTOM_WALLPAPERS = HOME / "Pictures/wallpapers"

POSITIONS = {"top": "Arriba", "bottom": "Abajo", "left": "Izquierda", "right": "Derecha"}
SIZES = {"Compacta": 24, "Normal": 28, "Grande": 34, "Extra grande": 42}
SIZE_MIN, SIZE_MAX = 20, 80
BAR_NAMES = {"main": "Barra principal", "second": "Segunda barra"}

DEFAULTS = {
    "theme": "carbonfox",
    "bars": {
        "main": {"enabled": True, "position": "top", "size": 28, "output": "all"},
        "second": {"enabled": False, "position": "bottom", "size": 28, "output": "all"},
    },
}

# System modules move to the second bar while it is visible on every monitor.
SYSTEM = ["custom/claude", "custom/llm", "cpu", "memory", "temperature", "backlight", "battery"]
MEDIA = ["custom/mpris"]
SESSION = ["custom/vpn", "network", "sway/language", "clock", "tray"]
MAIN_LEFT = ["custom/ctx-workspaces", "sway/mode", "sway/window"]
NOT_ROTATED = {"tray"}
# Characters of the current track shown on the second bar, which has room to spare
WIDE_TRACK = 50


class AppearanceError(Exception):
    pass


# --- Settings ---------------------------------------------------------------


def theme_names():
    return sorted(p.stem for p in (THEMES / "palettes").glob("*.toml"))


def load_palette(theme):
    try:
        palette = tomllib.loads((THEMES / "palettes" / f"{theme}.toml").read_text())
        palette["name"], palette["nvim"], palette["colors"], palette["ansi"]
    except (OSError, ValueError, KeyError) as error:
        raise AppearanceError(f"paleta {theme} inválida: {error}") from error
    return palette


@contextmanager
def locked():
    """Serialize load → change → apply: quick repeats of a shortcut run in parallel."""
    CURRENT.mkdir(parents=True, exist_ok=True)
    with open(CURRENT / ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def valid_size(value):
    return type(value) is int and SIZE_MIN <= value <= SIZE_MAX


def load_settings():
    """Stored settings; anything missing or invalid falls back to its default."""
    try:
        stored = json.loads(SETTINGS.read_text())
    except (OSError, ValueError):
        stored = {}
    stored = stored if isinstance(stored, dict) else {}
    settings = json.loads(json.dumps(DEFAULTS))
    if stored.get("theme") in theme_names():
        settings["theme"] = stored["theme"]
    bars = stored.get("bars")
    for name, bar in settings["bars"].items():
        saved = bars.get(name) if isinstance(bars, dict) else None
        if not isinstance(saved, dict):
            continue
        if name != "main" and isinstance(saved.get("enabled"), bool):
            bar["enabled"] = saved["enabled"]
        if saved.get("position") in list(POSITIONS):
            bar["position"] = saved["position"]
        if valid_size(saved.get("size")):
            bar["size"] = saved["size"]
        if isinstance(saved.get("output"), str) and saved["output"]:
            bar["output"] = saved["output"]
    return settings


def set_bar(settings, name, key, value):
    bar = settings["bars"][name]
    if key == "toggle":
        if name == "main":
            raise AppearanceError("la barra principal no se puede desactivar")
        if value is not None:
            raise AppearanceError("toggle no lleva valor")
        bar["enabled"] = not bar["enabled"]
    elif not value:
        raise AppearanceError(f"falta el valor de {key}")
    elif key == "position":
        if value not in POSITIONS:
            raise AppearanceError(f"posición inválida: {value} (usa {', '.join(POSITIONS)})")
        bar["position"] = value
    elif key == "size":
        size = int(value) if re.fullmatch(r"[0-9]{1,3}", value) else None
        if not valid_size(size):
            raise AppearanceError(f"tamaño inválido: {value} (entre {SIZE_MIN} y {SIZE_MAX})")
        bar["size"] = size
    elif key == "output":
        # Allowed, since the monitor may just be unplugged, but a typo hides the bar
        if value != "all" and (connected := outputs()) and value not in connected:
            print(f"aviso: {value} no está conectado (hay {', '.join(connected)})", file=sys.stderr)
        bar["output"] = value


# --- Rendering --------------------------------------------------------------


def waybar_config(settings):
    main, second = settings["bars"]["main"], settings["bars"]["second"]
    split = second["enabled"] and second["output"] == "all"
    layouts = {
        "main": (
            MAIN_LEFT,
            [*([] if split else SYSTEM), "bluetooth", "pulseaudio", *([] if split else MEDIA), *SESSION],
        ),
        "second": (MEDIA, SYSTEM),
    }
    result = []
    for name, bar in (("main", main), ("second", second)):
        if not bar["enabled"]:
            continue
        left, right = layouts[name]
        vertical = bar["position"] in ("left", "right")
        config = {
            "name": name,
            "position": bar["position"],
            "width" if vertical else "height": bar["size"],
            "spacing": 8,
            # With the default fixed-center, waybar keeps a (even empty) center block
            # pinned mid-bar and caps each side at half the width, which squeezed
            # sway/language down to "…". sway/window is on the left for the same reason.
            "fixed-center": False,
            "modules-left": left,
            "modules-right": right,
            "include": [str(CONFIG / "waybar/modules.jsonc")],
        }
        if bar["output"] != "all":
            config["output"] = [bar["output"]]
        if vertical:
            rotate = 90 if bar["position"] == "left" else 270
            config |= {m: {"rotate": rotate} for m in [*left, *right] if m not in NOT_ROTATED}
        if name == "second":
            track = config.setdefault("custom/mpris", {})
            track["exec"] = f"{SCRIPTS / 'mpris-marquee.sh'} {WIDE_TRACK}"
        result.append(config)
    return json.dumps(result, indent=2, ensure_ascii=False) + "\n"


def render_wallpaper(theme, palette):
    """Value for sway's `output * bg`: custom image, recolored base or solid color."""
    colors = palette["colors"]
    for ext in ("png", "jpg", "jpeg"):
        custom = CUSTOM_WALLPAPERS / f"{theme}.{ext}"
        if custom.is_file():
            return f'"{custom}" fill'
    solid = f"{colors['bg']} solid_color"
    if palette.get("wallpaper_solid") or not BASE_WALLPAPER.is_file():
        return solid
    tint = palette.get("wallpaper_tint")
    if not tint:
        return f'"{BASE_WALLPAPER}" fill'

    target = CURRENT / "wallpapers" / f"{theme}.jpg"
    sources = (BASE_WALLPAPER, THEMES / "palettes" / f"{theme}.toml")
    if target.is_file() and target.stat().st_mtime > max(s.stat().st_mtime for s in sources):
        return f'"{target}" fill'
    magick = shutil.which("magick")
    if not magick:
        return solid
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.tmp.jpg")
    gradient = ["(", *(f"xc:{c}" for c in (colors["bg_dark"], colors["surface"], tint, colors["fg"])), "+append"]
    command = [magick, str(BASE_WALLPAPER), "-colorspace", "gray", "-colorspace", "sRGB", "-type", "TrueColor", *gradient]
    command += ["-filter", "triangle", "-resize", "256x1!", ")", "-clut", "-quality", "92", str(tmp)]
    if subprocess.run(command, stdout=subprocess.DEVNULL).returncode != 0:
        tmp.unlink(missing_ok=True)
        return solid
    tmp.replace(target)
    return f'"{target}" fill'


def render(settings):
    """All generated files as {name: text}. Raises before anything is written."""
    theme = settings["theme"]
    palette = load_palette(theme)
    try:
        values = dict(palette["colors"])
        values |= {f"ansi_{k}": v for k, v in palette["ansi"].items()}
        values |= {f"{k}.bare": v.lstrip("#") for k, v in values.items()}
        values["nvim"] = palette["nvim"]
        values["wallpaper"] = render_wallpaper(theme, palette)
    except (OSError, KeyError, AttributeError, TypeError) as error:
        raise AppearanceError(f"paleta {theme} inválida: {error}") from error
    for name, bar in settings["bars"].items():
        # Same proportion as the original 13px text in a 28px bar
        values[f"{name}_font"] = str(min(22, max(10, round(bar["size"] * 13 / 28))))

    def token(match):
        if match[1] not in values:
            raise AppearanceError(f"token desconocido en plantilla: {match[1]}")
        return values[match[1]]

    files = {
        path.name: re.sub(r"\{\{([\w.]+)\}\}", token, path.read_text())
        for path in sorted((THEMES / "templates").iterdir())
    }
    files["waybar.json"] = waybar_config(settings)
    files["settings.json"] = json.dumps(settings, indent=2) + "\n"
    return files


# --- Applying ---------------------------------------------------------------


def run(*command):
    """Best effort: a program that is missing or not running never blocks the rest."""
    if not shutil.which(command[0]):
        return None
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=5)
    except subprocess.TimeoutExpired:
        print(f"{command[0]}: sin respuesta", file=sys.stderr)
        return None


def reload_desktop(files, changed):
    if "sway.conf" in changed:
        for line in files["sway.conf"].splitlines():
            if line and not line.startswith("#"):
                run("swaymsg", line)
    if changed & {"waybar.json", "waybar.css"}:
        run("swaymsg", "exec", str(SCRIPTS / "bar-launch.sh"))
    if "mako.conf" in changed:
        run("makoctl", "reload")
    if "tmux.conf" in changed:
        run("tmux", "source-file", str(CURRENT / "tmux.conf"))
        sessions = run("tmux", "list-sessions", "-F", "#{session_name}")
        for session in sessions.stdout.splitlines() if sessions else []:
            run(str(CONFIG / "tmux/ssh-status.sh"), session)
    if "alacritty.toml" in changed:
        # Windows opened before the import existed only watch the main config
        main_config = CONFIG / "alacritty/alacritty.toml"
        if main_config.is_file():
            os.utime(main_config)
    # wofi, swaylock and nvim read their file on start.


def apply(settings, reload=True, force=False):
    """Write what changed and reload the programs that use it (all of them if forced)."""
    files = render(settings)
    CURRENT.mkdir(parents=True, exist_ok=True)
    changed = set()
    for name, text in files.items():
        path = CURRENT / name
        if path.is_file() and path.read_text() == text:
            continue
        tmp = path.with_name(f".{name}.tmp")
        tmp.write_text(text)
        tmp.replace(path)
        changed.add(name)
    if reload:
        reload_desktop(files, set(files) if force else changed)


def set_theme(name):
    with locked():
        settings = load_settings()
        settings["theme"] = name
        apply(settings, force=True)


# --- Shortcuts --------------------------------------------------------------

KEY_NAMES = {
    "mod4": "Super", "$mod": "Super", "mod1": "Alt", "alt": "Alt", "ctrl": "Ctrl", "control": "Ctrl",
    "shift": "Shift", "bracketleft": "[", "bracketright": "]", "minus": "-", "space": "Espacio",
    "return": "Return", "escape": "Esc", "print": "Print", "left": "←", "down": "↓", "up": "↑", "right": "→",
    "xf86audiomute": "Mute", "xf86audiolowervolume": "Vol-", "xf86audioraisevolume": "Vol+",
    "xf86audiomicmute": "Mute mic", "xf86monbrightnessdown": "Brillo-", "xf86monbrightnessup": "Brillo+",
}  # fmt: skip


def key_label(combo):
    *mods, key = (KEY_NAMES.get(p.lower(), p.upper() if len(p) == 1 else p) for p in combo.split("+"))
    return "+".join(mods), key


def join_keys(combos):
    """['$mod+1', …, '$mod+0'] → 'Super+1-0'."""
    groups = {}
    for combo in combos:
        mods, key = key_label(combo)
        groups.setdefault(mods, []).append(key)
    labels = []
    for mods, keys in groups.items():
        if set("1234567890") <= set(keys):
            keys = ["1-0", *(k for k in keys if k not in "1234567890")]
        if set("←↓↑→") <= set(keys):
            keys = ["flechas", *(k for k in keys if k not in "←↓↑→")]
        joined = "/".join(keys)
        labels.append(f"{mods}+{joined}" if mods else joined)
    return ", ".join(labels)


def shortcuts():
    """(keys, description) for every bindsym, in file order.

    A `#? text` comment describes the consecutive bindsym lines below it.
    """
    rows = []
    for path in sorted((CONFIG / "sway/config.d").glob("*.conf")):
        mode, description, combos = "", None, []

        def flush():
            if combos:
                rows.append((join_keys(combos), mode + (description or "(sin descripción)")))
                combos.clear()

        for line in map(str.strip, path.read_text().splitlines()):
            binding = re.match(r"bindsym\s+((?:--\S+\s+)*)(\S+)\s+(.*)", line)
            if binding and description:
                combos.append(binding[2])
            elif binding:
                rows.append((join_keys([binding[2]]), f"{mode}(sin descripción) {binding[3]}"))
            else:
                flush()
                description = line[2:].strip() if line.startswith("#?") else None
                if start := re.match(r'mode\s+"?([^"{]+?)"?\s*\{', line):
                    mode = f"[modo {start[1]}] "
                elif line == "}":
                    mode = ""
        flush()
    return rows


def shortcut_lines():
    rows = shortcuts()
    width = max((len(keys) for keys, _ in rows), default=0) + 3
    return [f"{keys:<{width}}{description}" for keys, description in rows]


# --- Menus ------------------------------------------------------------------


def wofi(prompt, options, width=420, height=420):
    """Chosen option, or None if cancelled."""
    command = ["wofi", "--show", "dmenu", "--prompt", prompt, "--width", str(width), "--height", str(height)]
    # Without a cache, wofi would reorder the entries by use
    command += ["--cache-file", "/dev/null", "--define", "allow_markup=false"]
    try:
        result = subprocess.run(command, input="\n".join(options), stdout=subprocess.PIPE, text=True)
    except FileNotFoundError as error:
        raise AppearanceError("wofi no está instalado") from error
    return result.stdout.strip() or None


def notify(error):
    run("notify-send", "Apariencia", str(error), "-t", "4000")


def mark(selected):
    return "●" if selected else "○"


def outputs():
    result = run("swaymsg", "-t", "get_outputs", "-r")
    try:
        return [o["name"] for o in json.loads(result.stdout) if o.get("active")]
    except (AttributeError, ValueError):
        return []


def bar_menu(name):
    while True:
        settings = load_settings()
        bar = settings["bars"][name]
        actions = {}
        if name != "main":
            actions["Desactivar" if bar["enabled"] else "Activar"] = ("toggle", None)
        for position, label in POSITIONS.items():
            actions[f"{mark(bar['position'] == position)} Posición: {label}"] = ("position", position)
        for label, size in SIZES.items():
            actions[f"{mark(bar['size'] == size)} Tamaño: {label} ({size}px)"] = ("size", str(size))
        custom = f"Tamaño exacto… (actual: {bar['size']}px)"
        actions[custom] = None
        for output in ["all", *outputs()]:
            label = "Todos" if output == "all" else output
            actions[f"{mark(bar['output'] == output)} Monitor: {label}"] = ("output", output)
        actions["← Volver"] = None

        choice = wofi(f"{BAR_NAMES[name]}:", actions)
        if choice is None:
            return False
        if choice == custom:
            size = wofi(f"Tamaño en px ({SIZE_MIN}-{SIZE_MAX}):", [], height=80)
            if size is None:
                continue
            action = ("size", size)
        elif actions.get(choice) is None:
            return True
        else:
            action = actions[choice]
        try:
            with locked():
                settings = load_settings()
                set_bar(settings, name, *action)
                # Changing a hidden bar is a request to see it
                if action[0] != "toggle":
                    settings["bars"][name]["enabled"] = True
                apply(settings)
        except AppearanceError as error:
            notify(error)


def menu():
    while True:
        settings = load_settings()
        actions = {}
        for theme in theme_names():
            try:
                label = load_palette(theme)["name"]
            except AppearanceError:
                label = f"{theme} (archivo inválido)"
            actions[f"{mark(theme == settings['theme'])} Tema: {label}"] = ("theme", theme)
        for name, label in BAR_NAMES.items():
            bar = settings["bars"][name]
            state = f"{POSITIONS[bar['position']].lower()}, {bar['size']}px" if bar["enabled"] else "desactivada"
            actions[f"{label}: {state} →"] = ("bar", name)
        actions["Ver atajos →"] = ("keys", None)

        action = actions.get(wofi("Apariencia:", actions, height=320))
        if action is None:
            return
        kind, value = action
        if kind == "theme":
            try:
                set_theme(value)
            except AppearanceError as error:
                notify(error)
        elif kind == "keys":
            show_shortcuts()
            return
        elif not bar_menu(value):
            return


def show_shortcuts():
    wofi("Buscar atajo:", shortcut_lines(), width=860, height=640)


# --- Command line -----------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Temas, barras y atajos del escritorio (sin argumentos: menú).")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("menu", help="abrir el menú (por defecto)")
    theme = commands.add_parser("theme", help="listar los temas o cambiar de tema")
    theme.add_argument("name", nargs="?")
    bar = commands.add_parser("bar", help="configurar una barra")
    bar.add_argument("bar", choices=list(BAR_NAMES))
    bar.add_argument("key", choices=["toggle", "position", "size", "output"])
    bar.add_argument("value", nargs="?", help="top|bottom|left|right, píxeles, o monitor (all: todos)")
    keys = commands.add_parser("keys", help="ver los atajos de Sway")
    keys.add_argument("--print", action="store_true", help="imprimir en la terminal en vez de abrir wofi")
    regen = commands.add_parser("apply", help="regenerar los archivos del tema activo")
    regen.add_argument("--no-reload", action="store_true", help="no recargar los programas abiertos")
    args = parser.parse_args()

    if args.command in (None, "menu"):
        menu()
    elif args.command == "theme" and args.name is None:
        active = load_settings()["theme"]
        for name in theme_names():
            print("*" if name == active else " ", name)
    elif args.command == "theme":
        if args.name not in theme_names():
            raise AppearanceError(f"tema desconocido: {args.name} (hay {', '.join(theme_names())})")
        set_theme(args.name)
    elif args.command == "bar":
        with locked():
            settings = load_settings()
            set_bar(settings, args.bar, args.key, args.value)
            apply(settings)
    elif args.command == "keys" and args.print:
        print("\n".join(shortcut_lines()))
    elif args.command == "keys":
        show_shortcuts()
    elif args.command == "apply":
        with locked():
            apply(load_settings(), reload=not args.no_reload, force=True)


if __name__ == "__main__":
    try:
        main()
    except AppearanceError as error:
        sys.exit(f"appearance: {error}")
