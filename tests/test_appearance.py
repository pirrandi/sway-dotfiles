"""Tests for .config/scripts/appearance.py, run against a throwaway config dir."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / ".config/scripts/appearance.py"


class AppearanceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.config = self.tmp / "config"
        for name in ("themes", "sway", "waybar", "scripts", "alacritty"):
            shutil.copytree(
                REPO / ".config" / name, self.config / name, ignore=shutil.ignore_patterns("current", "ctx-binds.conf")
            )
        self.current = self.config / "themes/current"

    def run_cli(self, *args, ok=True):
        # No PATH to sway/mako/tmux and no session: nothing outside tmp is touched.
        env = {
            "HOME": str(self.tmp),
            "XDG_CONFIG_HOME": str(self.config),
            "PATH": "/nonexistent",
        }
        result = subprocess.run(
            [shutil.which("python3"), str(SCRIPT), *args], env=env, capture_output=True, text=True
        )
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def bars(self):
        return json.loads((self.current / "waybar.json").read_text())

    def test_every_theme_renders_every_template_without_leftover_tokens(self):
        themes = self.run_cli("theme").stdout.split()
        themes = [t for t in themes if t not in ("*",)]
        self.assertEqual(set(themes), {"carbonfox", "catppuccin-mocha", "green-screen", "gruvbox", "phosphor", "rose-pine", "vt220"})
        templates = {p.name for p in (REPO / ".config/themes/templates").iterdir()}
        for theme in themes:
            self.run_cli("theme", theme)
            for name in templates:
                text = (self.current / name).read_text()
                self.assertNotIn("{{", text, f"{theme}/{name}")
            self.assertEqual(json.loads((self.current / "settings.json").read_text())["theme"], theme)

    def test_unknown_theme_fails_and_keeps_current_state(self):
        self.run_cli("theme", "gruvbox")
        before = {p.name: p.read_text() for p in self.current.iterdir() if p.is_file()}
        self.assertIn("nope", self.run_cli("theme", "nope", ok=False).stderr)
        self.assertEqual(before, {p.name: p.read_text() for p in self.current.iterdir() if p.is_file()})

    def test_only_main_bar_by_default(self):
        self.run_cli("apply")
        (bar,) = self.bars()
        self.assertEqual((bar["name"], bar["position"], bar["height"]), ("main", "top", 28))
        self.assertIn("cpu", bar["modules-right"])

    def test_second_bar_toggles_on_and_off(self):
        self.run_cli("bar", "second", "toggle")
        main, second = self.bars()
        self.assertEqual((second["name"], second["position"]), ("second", "bottom"))
        self.assertIn("cpu", second["modules-right"])
        self.assertNotIn("cpu", main["modules-right"])
        self.run_cli("bar", "second", "toggle")
        self.assertEqual([b["name"] for b in self.bars()], ["main"])

    def test_horizontal_bar_uses_height_and_vertical_uses_width_and_rotation(self):
        self.run_cli("bar", "second", "toggle")
        for position in ("top", "bottom", "left", "right"):
            self.run_cli("bar", "second", "position", position)
            self.run_cli("bar", "second", "size", "40")
            second = self.bars()[1]
            vertical = position in ("left", "right")
            self.assertEqual(second["position"], position)
            self.assertEqual(second["width" if vertical else "height"], 40)
            self.assertNotIn("height" if vertical else "width", second)
            self.assertEqual("rotate" in second.get("cpu", {}), vertical)

    def test_now_playing_is_wider_on_the_second_bar(self):
        self.run_cli("bar", "second", "toggle")
        self.run_cli("bar", "second", "output", "DP-1")
        for position in ("bottom", "left"):
            self.run_cli("bar", "second", "position", position)
            main, second = self.bars()
            self.assertIn("custom/mpris", main["modules-right"])
            self.assertNotIn("custom/mpris", main)
            self.assertRegex(second["custom/mpris"]["exec"], r"/mpris-marquee\.sh 50$")
        self.assertEqual(second["custom/mpris"]["rotate"], 90)

    def marquee(self, track, width, frames):
        """First frames of the now-playing text for a fake player."""
        fake = self.tmp / "bin"
        fake.mkdir(exist_ok=True)
        (fake / "playerctl").write_text(f"#!/bin/sh\necho 'Playing|{track}'\nexec sleep 30\n")
        (fake / "playerctl").chmod(0o755)
        env = {"PATH": f"{fake}:/usr/bin", "LC_ALL": "C.UTF-8"}
        script = str(REPO / ".config/scripts/mpris-marquee.sh")
        with subprocess.Popen([script, str(width)], env=env, stdout=subprocess.PIPE, text=True) as process:
            texts = []
            while len(texts) < frames:
                if text := json.loads(process.stdout.readline())["text"]:
                    texts.append(text.removeprefix("▶ "))
            process.terminate()
        return texts

    def test_track_scrolls_even_when_it_fits(self):
        # "A - Bcd" padded to 9 columns, one step per frame, at a constant width
        self.assertEqual(self.marquee("A|Bcd", 9, 4), ["A - Bcd  ", " - Bcd  A", "- Bcd  A ", " Bcd  A -"])

    def test_long_track_still_scrolls_with_a_separator(self):
        self.assertEqual(self.marquee("A|Bcdefg", 6, 2), ["A - Bc", " - Bcd"])

    def test_bar_limited_to_one_monitor_keeps_main_bar_complete(self):
        self.run_cli("bar", "second", "toggle")
        self.run_cli("bar", "second", "output", "DP-1")
        main, second = self.bars()
        self.assertEqual(second["output"], ["DP-1"])
        self.assertNotIn("output", main)
        self.assertIn("cpu", main["modules-right"])

    def test_invalid_bar_values_are_rejected(self):
        self.run_cli("apply")
        before = self.bars()
        for args in (("position", "middle"), ("size", "5"), ("size", "big"), ("size", "500")):
            self.run_cli("bar", "main", *args, ok=False)
        self.run_cli("bar", "main", "toggle", ok=False)
        self.run_cli("bar", "second", "toggle", "off", ok=False)
        self.run_cli("bar", "main", "output", "", ok=False)
        self.assertEqual(self.bars(), before)

    def test_bar_settings_survive_theme_change(self):
        self.run_cli("bar", "main", "position", "bottom")
        self.run_cli("theme", "rose-pine")
        self.assertEqual(self.bars()[0]["position"], "bottom")

    def test_corrupt_settings_fall_back_to_defaults(self):
        self.current.mkdir(exist_ok=True)
        for broken in ("{not json", "[]", '{"theme": 3, "bars": {"main": {"position": "x", "size": null}}}'):
            (self.current / "settings.json").write_text(broken)
            self.run_cli("apply")
            self.assertEqual(self.bars()[0]["position"], "top")

    def test_every_keybinding_is_listed_with_a_description(self):
        rows = self.run_cli("keys", "--print").stdout.splitlines()
        self.assertTrue(rows)
        text = "\n".join(rows)
        for expected in ("Super+Return", "Super+1-0", "Super+Shift+1-0", "Super+I", "Super+Shift+D", "Super+Shift+B"):
            self.assertRegex(text, rf"(?m)^{re.escape(expected)}\s{{2,}}\S")
        self.assertNotIn("(sin descripción)", text)

    def test_undocumented_binding_is_shown_with_its_command(self):
        (self.config / "sway/config.d/zz.conf").write_text("bindsym $mod+F11 exec foo --bar\n")
        self.assertRegex(self.run_cli("keys", "--print").stdout, r"Super\+F11\s+.*exec foo --bar")

    def run_menu(self, *answers):
        """Drive the menu with a fake wofi that answers in order, then cancels."""
        fake = self.tmp / "bin"
        fake.mkdir(exist_ok=True)
        (self.tmp / "answers").write_text("".join(a + "\n" for a in answers))
        (fake / "wofi").write_text(
            f"#!{shutil.which('python3')}\n"
            "import sys, pathlib\n"
            "options = sys.stdin.read().splitlines()\n"
            f"path = pathlib.Path({str(self.tmp / 'answers')!r})\n"
            "answer, *rest = path.read_text().splitlines() or ['']\n"
            "path.write_text(''.join(r + '\\n' for r in rest))\n"
            "assert not options or not answer or answer in options, (answer, options)\n"
            "print(answer)\n"
        )
        (fake / "wofi").chmod(0o755)
        env = {"HOME": str(self.tmp), "XDG_CONFIG_HOME": str(self.config), "PATH": str(fake)}
        result = subprocess.run(
            [shutil.which("python3"), str(SCRIPT)], env=env, capture_output=True, text=True
        )
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual((self.tmp / "answers").read_text(), "")

    def test_menu_changes_theme_and_bars(self):
        self.run_menu(
            "○ Tema: Gruvbox",
            "Segunda barra: desactivada →",
            "○ Posición: Izquierda",
            "Tamaño exacto… (actual: 28px)",
            "50",
            "← Volver",
            "Barra principal: arriba, 28px →",
            "○ Tamaño: Grande (34px)",
        )
        main, second = self.bars()
        self.assertEqual((second["position"], second["width"], main["height"]), ("left", 50, 34))
        self.assertEqual(json.loads((self.current / "settings.json").read_text())["theme"], "gruvbox")

    def test_menu_ignores_an_invalid_exact_size(self):
        self.run_menu("Barra principal: arriba, 28px →", "Tamaño exacto… (actual: 28px)", "999")
        self.assertFalse((self.current / "waybar.json").exists())

    def test_menu_survives_a_broken_palette(self):
        (self.config / "themes/palettes/broken.toml").write_text("name = ")
        self.run_menu("○ Tema: broken (archivo inválido)", "○ Tema: Gruvbox")
        self.assertEqual(json.loads((self.current / "settings.json").read_text())["theme"], "gruvbox")

    def test_concurrent_toggles_are_not_lost(self):
        self.run_cli("apply")
        env = {"HOME": str(self.tmp), "XDG_CONFIG_HOME": str(self.config), "PATH": "/nonexistent"}
        command = [shutil.which("python3"), str(SCRIPT), "bar", "second", "toggle"]
        for count in (7, 8):  # odd: ends enabled; 7 + 8 is odd again
            running = [subprocess.Popen(command, env=env, stderr=subprocess.PIPE) for _ in range(count)]
            for process in running:
                self.assertEqual(process.communicate()[1], b"")
                self.assertEqual(process.returncode, 0)
            self.assertEqual(len(self.bars()), 2)

    def fake_swaymsg(self):
        log = self.tmp / "swaymsg.log"
        log.write_text("")
        fake = self.tmp / "bin"
        fake.mkdir(exist_ok=True)
        (fake / "swaymsg").write_text(f'#!/bin/sh\necho "$*" >> "{log}"\n')
        (fake / "swaymsg").chmod(0o755)
        return log, {"HOME": str(self.tmp), "XDG_CONFIG_HOME": str(self.config), "PATH": str(fake)}

    def test_reapplying_an_unchanged_theme_reloads_again(self):
        log, env = self.fake_swaymsg()
        self.run_cli("theme", "gruvbox")
        for args in (["apply"], ["theme", "gruvbox"]):
            log.write_text("")
            subprocess.run([shutil.which("python3"), str(SCRIPT), *args], env=env, check=True)
            self.assertIn("client.focused", log.read_text())
            self.assertIn("bar-launch.sh", log.read_text())

    def test_wallpaper_is_solid_when_the_theme_asks_for_it(self):
        (self.tmp / "Pictures").mkdir()
        image = self.tmp / "Pictures/wallpaper.jpg"
        image.write_bytes(b"")
        self.run_cli("theme", "vt220")
        self.assertIn("output * bg #000000 solid_color", (self.current / "sway.conf").read_text())
        self.run_cli("theme", "carbonfox")
        self.assertIn(f'output * bg "{image}" fill', (self.current / "sway.conf").read_text())

    def test_neovim_scheme_exists_for_every_theme(self):
        from_plugins = {"carbonfox", "catppuccin-mocha", "gruvbox", "rose-pine"}
        own = {p.stem for p in (REPO / ".config/nvim/colors").glob("*.lua")}
        for path in (REPO / ".config/themes/palettes").glob("*.toml"):
            scheme = re.search(r'(?m)^nvim = "(.+)"', path.read_text())[1]
            self.assertIn(scheme, from_plugins | own, path.name)

    @unittest.skipUnless(shutil.which("zsh"), "zsh not installed")
    def test_open_shell_follows_theme_changes(self):
        self.run_cli("theme", "gruvbox")
        cli = f"PATH=/nonexistent {shutil.which('python3')} {SCRIPT}"
        script = f"""
            FZF_BASE_OPTS='--height=40%'
            source {self.config}/themes/shell.zsh
            show() {{ print -r -- "$THEME[green] $ZSH_HIGHLIGHT_STYLES[command] ${{(M)FZF_DEFAULT_OPTS:#*$THEME[surface]*}}" }}
            show
            {cli} theme vt220
            _theme_precmd; show
            _theme_load || print unchanged
        """
        env = {"HOME": str(self.tmp), "XDG_CONFIG_HOME": str(self.config), "PATH": os.environ["PATH"]}
        result = subprocess.run(["zsh", "-fc", script], env=env, capture_output=True, text=True)
        self.assertEqual(result.stderr, "")
        lines = [line for line in result.stdout.splitlines() if line.startswith(("#", "unchanged"))]
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith("#b8bb26 fg=#b8bb26 --height=40%"), lines[0])
        self.assertTrue(lines[1].startswith("#41d867 fg=#41d867 --height=40%"), lines[1])
        self.assertEqual(lines[2], "unchanged")

    def test_theme_change_wakes_terminals_that_only_watch_the_main_config(self):
        main = self.config / "alacritty/alacritty.toml"
        os.utime(main, (1, 1))
        content = main.read_text()
        self.run_cli("apply")
        os.utime(main, (1, 1))
        self.run_cli("bar", "main", "size", "30")
        self.assertEqual(main.stat().st_mtime, 1)
        self.run_cli("theme", "gruvbox")
        self.assertGreater(main.stat().st_mtime, 1)
        self.assertEqual(main.read_text(), content)

    def test_launcher_is_not_matched_by_the_waybar_signal(self):
        # Keybindings run `pkill -RTMIN+1 waybar`, which matches any name containing it
        config = (self.config / "sway/config.d/autostart.conf").read_text()
        launcher = re.search(r"exec_always \S*/(\S+launch\S*)", config)[1]
        self.assertNotIn("waybar", launcher)
        self.assertTrue((REPO / ".config/scripts" / launcher).is_file())

    def test_launcher_keeps_the_running_bar_if_generation_fails(self):
        shutil.rmtree(self.config / "themes/palettes")
        fake = self.tmp / "bin"
        fake.mkdir()
        log = self.tmp / "calls.log"
        for name in ("pkill", "pgrep", "waybar", "notify-send"):
            (fake / name).write_text(f'#!/bin/sh\necho {name} >> "{log}"\nexit 1\n')
            (fake / name).chmod(0o755)
        env = {
            "HOME": str(self.tmp), "XDG_CONFIG_HOME": str(self.config), "XDG_RUNTIME_DIR": str(self.tmp),
            "PATH": f"{fake}:/usr/bin",
        }  # fmt: skip
        # The appearance.py call finds no sway: its socket is not in this environment
        result = subprocess.run([str(self.config / "scripts/bar-launch.sh")], env=env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(log.read_text().split(), ["notify-send"])

    def test_no_duplicate_keybindings(self):
        seen = {}
        mode = ""
        for path in sorted((REPO / ".config/sway/config.d").glob("*.conf")):
            for line in path.read_text().splitlines():
                words = line.split()
                if words[:1] == ["mode"]:
                    mode = words[1]
                elif words == ["}"]:
                    mode = ""
                elif words[:1] == ["bindsym"]:
                    combo = next(w for w in words[1:] if not w.startswith("--"))
                    key = (mode, frozenset(combo.lower().replace("mod1", "alt").split("+")))
                    self.assertNotIn(key, seen, f"{combo} in {path.name}")
                    seen[key] = path


if __name__ == "__main__":
    unittest.main()
