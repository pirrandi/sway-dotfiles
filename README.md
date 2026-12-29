# sway-dotfiles

Configuración personal para **Arch Linux + Sway**. Ligera en recursos, completa en funciones: un solo `install.sh` deja cualquier máquina con el mismo entorno.

![Escritorio](assets/sway-preview.png)
![Pantalla de bloqueo](assets/lockscreen-preview.png)

## Stack

| Componente | Herramienta |
|------------|-------------|
| Gestor de ventanas | Sway (Wayland) |
| Barra | Waybar |
| Launcher | Wofi |
| Terminal | Alacritty + tmux |
| Shell | Zsh + Powerlevel10k (sin Oh My Zsh) |
| Herramientas de consola | fzf, eza, bat, delta, lazygit, zoxide |
| Acceso remoto | Tailscale SSH + mosh |
| Editor | Neovim + LazyVim |
| Notificaciones | Mako |
| Bloqueo | Swaylock-effects + swayidle |

**Principios**

- Nada de frameworks pesados: plugins de zsh desde los paquetes del sistema, sin OMZ ni TPM.
- Los módulos de Waybar reaccionan a eventos (workspaces, MPRIS) en lugar de consultar cada segundo.
- Lo específico de cada máquina (monitores, contextos) queda fuera del repositorio.

## Instalación

Requisitos: Arch Linux (o derivada) y `git`. El instalador usa [gum](https://github.com/charmbracelet/gum) para la interfaz y lo instala si falta.

```bash
git clone https://github.com/Pirrandi/sway-dotfiles.git ~/.dotfiles
cd ~/.dotfiles
./install.sh
```

El instalador es interactivo: **primero pregunta todo, muestra un resumen y solo instala si confirmas**. Si cancelas en el resumen, no se modifica nada.

**Qué pregunta**

| Pregunta | Por defecto |
|----------|-------------|
| Componentes opcionales: Neovim + LazyVim, utilidades (portapapeles, luz azul, swappy, warpd), VPN WireGuard, Flatpak, Spotify, MangoHud, OTPClient | Todos menos OTPClient |
| Instalar `yay` para acceder a AUR (solo si no está) | Sí |
| Agregar los repositorios de BlackArch (solo el repo, sin herramientas) | No |
| Herramientas de invitado (solo si detecta una VM: VMware, VirtualBox, QEMU/KVM) | Sí |
| Usar zsh como shell por defecto (solo si no lo es) | Sí |

**Qué hace**

1. Instala los paquetes oficiales y los de AUR según lo elegido. La base de Sway siempre se instala.
2. Descarga Powerlevel10k.
3. Crea un symlink en `~/.config/` para cada carpeta de `.config/` del repositorio, además de `~/.zshrc` y `~/.p10k.zsh`. Si ya existe una carpeta real, la respalda como `*.bak`.
4. Crea `output.conf` a partir de la plantilla y genera los atajos de contexto.
5. Descarga el wallpaper, genera el tema y, si corresponde, los plugins de LazyVim.

Cada paso muestra su progreso; la salida completa queda en `~/.cache/sway-dotfiles-install.log`. Si un paso falla, se muestran las últimas líneas del log.

### Después de instalar

1. Cierra sesión y entra a Sway desde la TTY: `sway`.
2. Ajusta los monitores en `~/.config/sway/config.d/output.conf` (nombres con `swaymsg -t get_outputs`).
3. El prompt ya viene configurado en `.p10k.zsh` (carbonfox + iconos). `p10k configure` lo sobrescribe.
4. Abre `nvim` una vez para que compile los parsers de Treesitter y revisa `:checkhealth`.

## Contextos

Los workspaces se agrupan en **contextos** (`personal`, `work`, …). Cada contexto tiene sus propios workspaces del 1 al 10, y `Super+1-0` siempre actúa sobre el contexto activo. Así se mantienen separados el trabajo y lo personal sin mezclar ventanas.

- Los contextos se definen en `~/.config/scripts/contexts.txt` (uno por línea).
- Se crean nuevos desde el menú `Super+Ctrl+W`, que también regenera los atajos `Super+F1-Fn`.
- La barra muestra los workspaces del contexto activo: `personal: ●1 ○2 ○3`.

## Apariencia: temas y barras

`Super+Shift+D` abre el menú de apariencia. Todo se aplica al instante y se recuerda entre sesiones.

- **Temas**: Carbonfox, Catppuccin Mocha, Green Screen (`#00ff00` sobre negro, casi monocromo), Gruvbox, Phosphor (casi negro, con acento verde), Rosé Pine y VT220 (terminal clásica: fósforo verde sobre negro, sin imagen de fondo). Cambian los colores de Sway, Waybar, Wofi, Mako, Swaylock, Alacritty, tmux, la shell (prompt, resaltado, autocompletado y fzf) y Neovim, y recolorean el wallpaper. Las terminales abiertas se actualizan en el siguiente prompt; Neovim, en las ventanas nuevas.
- **Barras**: la principal y una segunda opcional (`Super+Shift+B`), cada una con su posición (arriba, abajo, izquierda, derecha), tamaño y monitor. Si la segunda está en todos los monitores, se lleva los módulos del sistema y el reproductor.

También desde la terminal:

```bash
~/.config/scripts/appearance.py theme gruvbox
~/.config/scripts/appearance.py bar second toggle
~/.config/scripts/appearance.py bar second position left   # top, bottom, left, right
~/.config/scripts/appearance.py bar main size 34           # píxeles, de 20 a 80
~/.config/scripts/appearance.py bar second output DP-1     # all: todos los monitores
```

**Agregar un tema**: copia un archivo de `.config/themes/palettes/` y cambia sus colores; aparece solo en el menú. Para usar un wallpaper propio en un tema, guárdalo como `~/Pictures/wallpapers/<tema>.png` (o `.jpg`); con `wallpaper_solid = true` en la paleta queda un color liso.

Los colores se editan en `palettes/` y su uso en `templates/`; `themes/current/` se genera y no se versiona. Después de editar: `appearance.py apply`. Tests: `python3 -m unittest discover -s tests`.

## Atajos

**`Super+I` muestra y busca todos los atajos de Sway.** La lista sale de los comentarios `#?` de `.config/sway/config.d/`, así que un atajo nuevo aparece solo.

`Super` es la tecla Windows.

### Ventanas y sesión

| Atajo | Acción |
|-------|--------|
| `Super+Return` | Terminal |
| `Super+D` | Launcher |
| `Super+Q` | Cerrar ventana |
| `Super+H/J/K/L` o flechas | Mover el foco |
| `Super+Shift+H/J/K` o flechas | Mover la ventana (`Super+Shift+L` bloquea; usa `Super+Shift+→`) |
| `Super+F` | Pantalla completa |
| `Super+Shift+Space` | Alternar flotante |
| `Super+T` / `Super+Shift+T` / `Super+S` | Layout normal / pestañas / apilado |
| `Super+Shift+I` | Modo redimensionar |
| `Super+Shift+R` | Recargar Sway |
| `Super+Shift+L` | Bloquear pantalla |
| `Super+Shift+Q` | Salir de Sway |

### Contextos y workspaces

| Atajo | Acción |
|-------|--------|
| `Super+1-0` | Ir al workspace N del contexto activo |
| `Super+Shift+1-0` | Mover la ventana al workspace N del contexto activo |
| `Super+F1-Fn` | Cambiar de contexto |
| `Super+Ctrl+W` | Menú de contextos (ir, mover, crear) |
| `Super+Ctrl+M` | Mover la ventana a cualquier workspace de cualquier contexto |
| `Super+Tab` | Volver al workspace anterior |

### Utilidades

| Atajo | Acción |
|-------|--------|
| `Print` | Captura completa → `~/Pictures/Screenshots` + portapapeles |
| `Super+Print` | Captura de un área → `~/Pictures/Screenshots` + portapapeles |
| `Super+Shift+S` | Captura de un área solo al portapapeles |
| `Super+Ctrl+S` | Captura de un área → editor swappy |
| `Super+Shift+V` | Historial del portapapeles |
| `Super+I` | Ver y buscar atajos |
| `Super+Shift+D` | Apariencia: tema y barras |
| `Super+Shift+B` | Mostrar u ocultar la segunda barra |
| `Super+Space` | Complementos: filtro de luz azul, historial del portapapeles (activar o borrar), no molestar |
| `Super+Shift+A` | Elegir salida de audio |
| `Super+Ctrl+Space` | Cambiar distribución de teclado (us / latam) |
| `Super+Alt+C/X/G/S` | warpd: mouse con teclado (normal / hint / grid / screen); `Esc` para salir |
| `Super+O` / `Super+Alt+M` | Scratchpad: OTPClient / Spotify |

### tmux

El prefijo es `Ctrl+A`.

| Atajo | Acción |
|-------|--------|
| `Prefijo` + `\|` / `-` | Dividir en vertical / horizontal |
| `Prefijo` + `H/J/K/L` (minúsculas) | Moverse entre paneles |
| `Prefijo` + `H/J/K/L` (mayúsculas) | Redimensionar panel |
| `Prefijo` + `Ctrl+H/L` | Ventana anterior / siguiente |
| `Prefijo` + `q` / `Q` | Cerrar panel / ventana |
| `Prefijo` + `r` | Recargar configuración |

### Zsh

| Atajo | Acción |
|-------|--------|
| `Ctrl+R` | Buscar en el historial (fzf) |
| `Ctrl+T` | Insertar archivo (fzf) |
| `Alt+C` | Entrar a un directorio (fzf) |
| `z <parte>` / `zi` | Saltar a un directorio frecuente / elegirlo con fzf (zoxide) |
| `↑` / `↓` | Buscar en el historial por lo ya escrito |
| `Ctrl+←/→` | Moverse por palabras |
| `Ctrl+Backspace` / `Alt+Backspace` | Borrar la palabra anterior |

## Terminal: tmux + acceso remoto

Alacritty abre siempre la sesión persistente `main` de tmux. Si `main` ya está abierta en otra ventana, se crea una sesión desechable que se destruye al cerrarla.

| Atajo / comando | Acción |
|-----------------|--------|
| `F12` | Desactiva este tmux para controlar uno anidado (la barra muestra `OFF`); `F12` de nuevo lo reactiva |
| `Prefijo` + `S` | Selector de sesiones |
| `tm` | Abrir o adjuntarse a `main` |
| `tphone` | Sesión agrupada con `main`: comparte las ventanas pero elige su propia ventana activa (para el teléfono) |

- La barra se pone roja (`SSH`) cuando la sesión llega por SSH.
- `ssh` y `mosh` ponen el panel con fondo azul petróleo y letras verdes mientras dura la conexión; su pestaña en la barra usa los mismos tonos.

### Acceso desde el teléfono

`./remote-access.sh` deja la máquina accesible solo dentro de tu tailnet, sin puertos abiertos a internet ni a la red local. Es idempotente: se puede volver a ejecutar sin problemas.

1. Instala Tailscale y mosh y activa **Tailscale SSH**: la autenticación la hace tu cuenta de Tailscale y `sshd` queda deshabilitado.
2. Si `systemd-resolved` está activo, enlaza `/etc/resolv.conf` a su stub y configura NetworkManager para usarlo; sin esto MagicDNS no funciona. Respalda el archivo anterior en `/etc/resolv.conf.bak`.
3. Abre los puertos de mosh (UDP 60000-61000) solo en `tailscale0`, si hay ufw o firewalld.
4. Muestra los pasos para el teléfono y las recomendaciones de seguridad: 2FA en la cuenta, Tailnet Lock y ACL con `"action": "check"`.

En el teléfono: instala Tailscale con la misma cuenta y un cliente de terminal (Termius, Blink Shell o Termux). Conéctate a `<usuario>@<máquina>` por SSH o mosh, sin contraseña ni llave.

Al entrar por SSH o mosh, `.zshrc` abre directamente la sesión `phone` agrupada con `main` (la crea si no existe), así que no hace falta configurar un comando de inicio en el cliente. `Prefijo` + `d` se desconecta (la sesión sigue viva para retomarla después) y cierra la conexión.

## Tema e iconos

El tema por defecto es **carbonfox** ([nightfox.nvim](https://github.com/EdenEast/nightfox.nvim)). bat, delta (diffs de git), lazygit y Discord todavía lo usan siempre: no siguen al selector de temas. Fondo `#161616`, texto `#f2f4f8`, acento azul `#78a9ff`, rosa `#ff7eb6`, verde `#25be6a` y rojo `#ee5396`.

La barra de tmux, el prompt y fzf usan iconos de **Nerd Font v3**, así que la terminal tiene que usar una Nerd Font (el instalador trae JetBrainsMono Nerd Font para Alacritty). Desde el teléfono:

- **Termux**: copia una Nerd Font (por ejemplo `JetBrainsMonoNerdFont-Regular.ttf`) a `~/.termux/font.ttf` y ejecuta `termux-reload-settings`.
- **Termius**: desde la versión 6.3.5 sus fuentes incluyen Nerd Font v3; elige *JetBrains Mono* en la configuración de la terminal.
- **Blink Shell (iOS)**: agrega una Nerd Font en *Settings → Appearance* y selecciónala.

Sin una Nerd Font los iconos se ven como cuadros o signos de interrogación.

## Personalización

| Qué | Dónde |
|-----|-------|
| Monitores y asignación de workspaces | `~/.config/sway/config.d/output.conf` (no versionado) |
| Contextos | `~/.config/scripts/contexts.txt` (no versionado) |
| Perfiles de VPN (WireGuard) | `~/.config/scripts/vpn-profiles.txt`, uno por línea (no versionado) |
| Límite del historial del portapapeles | `.config/cliphist/config` |
| Sensor de temperatura | `hwmon-path-abs` en `.config/waybar/modules.jsonc` |
| Distribuciones de teclado | `.config/sway/config.d/input.conf` |
| Plugins de Neovim | `.config/nvim/lua/plugins/` |

## Estructura

```
.
├── install.sh
├── remote-access.sh  # acceso desde el teléfono (Tailscale SSH + mosh)
├── .zshrc / .p10k.zsh
└── .config/
    ├── sway/         # config + config.d/ (atajos, tema, inicio, entrada)
    ├── waybar/       # definición de los módulos de la barra
    ├── themes/       # palettes/ (un archivo por tema) y templates/
    ├── scripts/      # appearance.py (temas, barras, atajos), contextos, capturas, audio, VPN, módulos de la barra
    ├── nvim/         # LazyVim
    ├── tmux/         # tema, attach.sh (sesión main), ssh-status.sh (barra roja por SSH)
    ├── bat/  git/  lazygit/   # carbonfox; git/ solo visual (delta), sin datos de usuario
    ├── alacritty/  wofi/  mako/  swaylock/
    ├── environment.d/  fontconfig/  MangoHud/
```
