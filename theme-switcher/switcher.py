#!/usr/bin/env python3
"""Wallpaper picker and safe color-theme applier for the repository dotfiles."""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import random
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from contextlib import contextmanager

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((Path(__file__).with_name("config.json")).read_text(encoding="utf-8"))
RUNTIME = ROOT / CONFIG.get("runtime_dir", ".wallpaper-theme")
WALLPAPERS = ROOT / CONFIG["wallpaper_dir"]
EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + f".tmp-{os.getpid()}")
    try:
        temp.write_text(content, encoding="utf-8")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def runtime_lock():
    RUNTIME.mkdir(parents=True, exist_ok=True)
    with (RUNTIME / "switcher.lock").open("a", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def list_images() -> list[Path]:
    if not WALLPAPERS.is_dir():
        raise RuntimeError(f"Wallpaper folder not found: {WALLPAPERS}")
    result = []
    for path in sorted(WALLPAPERS.iterdir(), key=lambda p: p.name.casefold()):
        if path.is_file() and path.suffix.lower() in EXTENSIONS:
            try:
                with Image.open(path) as image:
                    image.verify()
                result.append(path)
            except (OSError, ValueError):
                continue
    return result


def rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def hx(color: tuple[int, int, int]) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(x))) for x in color)


def luminance(color: tuple[int, int, int]) -> float:
    vals = [v / 255 for v in color]
    vals = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def contrast(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def readable_foreground(bg: tuple[int, int, int], preferred: tuple[int, int, int]) -> tuple[int, int, int]:
    if contrast(bg, preferred) >= 4.5:
        return preferred
    # Find the smallest RGB change toward either endpoint that clears WCAG AA.
    candidates = []
    for endpoint in ((0, 0, 0), (255, 255, 255)):
        for step in range(1, 257):
            amount = step / 256
            candidate = tuple(round(a + (b - a) * amount) for a, b in zip(preferred, endpoint))
            if contrast(bg, candidate) >= 4.5:
                distance = sum((a - b) ** 2 for a, b in zip(preferred, candidate))
                candidates.append((distance, candidate))
                break
    if not candidates:
        return max(((0, 0, 0), (255, 255, 255)), key=lambda color: contrast(bg, color))
    return min(candidates, key=lambda item: item[0])[1]


def normalize_theme(theme: dict[str, str]) -> dict[str, str]:
    """Enforce readable foreground, accents, selection, cursor and ANSI colors."""
    normalized = dict(theme)
    bg = rgb(normalized["background"])
    normalized["accent"] = hx(readable_foreground(bg, rgb(normalized["accent"])))
    normalized["cursor"] = hx(readable_foreground(bg, rgb(normalized["cursor"])))
    normalized["selection_background"] = hx(readable_foreground(
        bg, rgb(normalized["selection_background"])))
    normalized["foreground"] = hx(readable_foreground(bg, rgb(normalized["foreground"])))
    normalized["selection_foreground"] = hx(readable_foreground(
        rgb(normalized["selection_background"]), rgb(normalized["selection_foreground"])))
    normalized["cursor_text_color"] = hx(readable_foreground(
        rgb(normalized["cursor"]), rgb(normalized["foreground"])))
    for index in range(16):
        key = f"color{index}"
        normalized[key] = hx(readable_foreground(bg, rgb(normalized[key])))
    return normalized


def extract_palette(image_path: Path) -> dict[str, str]:
    with Image.open(image_path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
        image.thumbnail((240, 160))
        quantized = image.quantize(colors=16, method=Image.Quantize.MEDIANCUT)
        palette = quantized.getpalette()
        colors = []
        for index, count in enumerate(quantized.getcolors() or []):
            amount, palette_index = count
            colors.append((amount, tuple(palette[palette_index * 3:palette_index * 3 + 3])))
    if not colors:
        raise ValueError(f"Could not extract colors from {image_path.name}")
    colors.sort(key=lambda item: item[0], reverse=True)
    base = [color for _, color in colors]
    dark = min(base, key=luminance)
    light = max(base, key=luminance)
    accent = max(base, key=lambda c: (max(c) - min(c)) * (0.35 + luminance(c)))
    background = tuple(round(channel * 0.68) for channel in dark)
    if luminance(background) > 0.36:
        background = tuple(round(channel * 0.48) for channel in background)
    foreground = readable_foreground(background, light)
    vivid = sorted(base, key=lambda c: (max(c) - min(c)) * (0.5 + luminance(c)), reverse=True)
    ansi = []
    for i in range(8):
        candidate = vivid[i % len(vivid)]
        if i == 0:
            candidate = tuple(round(v * 0.42) for v in background)
        elif i == 7:
            candidate = readable_foreground(background, light)
        ansi.append(candidate)
    bright = [tuple(round(v + (255 - v) * 0.3) for v in c) for c in ansi]
    bright[0] = tuple(round(v * 0.52) for v in foreground)
    bright[7] = foreground
    palette_out = {
        "background": hx(background), "foreground": hx(foreground),
        "cursor": hx(accent), "selection_background": hx(accent),
        "selection_foreground": hx(readable_foreground(accent, foreground)),
        "accent": hx(accent),
    }
    for i, color in enumerate(ansi + bright):
        palette_out[f"color{i}"] = hx(color)
    return palette_out


def parse_kitty_theme(path: Path) -> dict[str, str]:
    allowed = {"background", "foreground", "cursor", "selection_background", "selection_foreground"}
    allowed.update(f"color{i}" for i in range(16))
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"([a-zA-Z0-9_]+)\s+(#[0-9a-fA-F]{6})(?:\s+.*)?$", line)
        if match and match.group(1) in allowed:
            values[match.group(1)] = match.group(2).lower()
    if "background" not in values or "foreground" not in values:
        raise ValueError("Kitty theme needs background and foreground hex values")
    values.setdefault("accent", values.get("cursor", values["foreground"]))
    for i in range(16):
        values.setdefault(f"color{i}", values["foreground"])
    values.setdefault("cursor", values["accent"])
    values.setdefault("selection_background", values["accent"])
    values.setdefault("selection_foreground", values["foreground"])
    return values


def image_theme_path(image_path: Path) -> Path:
    stat = image_path.stat()
    identity = hashlib.sha256(str(image_path.resolve()).encode()).hexdigest()[:16]
    return RUNTIME / "themes" / f"wallpaper-{identity}-{stat.st_mtime_ns}-{stat.st_size}.json"


def load_theme(image_path: Path) -> dict[str, str]:
    # A user-imported Kitty theme named after the wallpaper remains an explicit override.
    imported = RUNTIME / "themes" / (image_path.stem + ".json")
    theme_file = imported if imported.is_file() else image_theme_path(image_path)
    if theme_file.is_file():
        try:
            theme = json.loads(theme_file.read_text(encoding="utf-8"))
            required = ["background", "foreground", "cursor", "selection_background",
                        "selection_foreground", "accent"] + [f"color{i}" for i in range(16)]
            if (all(isinstance(theme.get(k), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", theme[k])
                    for k in required)):
                return normalize_theme(theme)
        except (OSError, ValueError):
            pass
    theme = normalize_theme(extract_palette(image_path))
    atomic_write(theme_file, json.dumps(theme, ensure_ascii=False, indent=2) + "\n")
    return theme


def ensure_runtime_palette() -> None:
    """Keep existing app imports valid before the first wallpaper selection."""
    RUNTIME.mkdir(parents=True, exist_ok=True)
    if all((RUNTIME / name).is_file() for name in ("kitty.conf", "palette.css", "palette.rasi")):
        return
    try:
        theme = normalize_theme(parse_kitty_theme(ROOT / "kitty" / "kitty.conf"))
    except (OSError, ValueError):
        images = list_images()
        if not images:
            return
        theme = normalize_theme(extract_palette(images[0]))
    for name, content in (("kitty.conf", kitty_config(theme)),
                          ("palette.css", css_config(theme)),
                          ("palette.rasi", rasi_config(theme))):
        target = RUNTIME / name
        if not target.exists():
            atomic_write(target, content)


def kitty_config(theme: dict[str, str]) -> str:
    keys = ["background", "foreground", "cursor", "cursor_text_color", "selection_background",
            "selection_foreground"] + [f"color{i}" for i in range(16)]
    return "# Generated by theme-switcher; do not edit.\n" + "\n".join(f"{key} {theme[key]}" for key in keys) + "\n"


def css_config(theme: dict[str, str]) -> str:
    bg, fg, accent = theme["background"], theme["foreground"], theme["accent"]
    on_accent = theme["selection_foreground"]
    secondary = theme["color8"]
    return ("/* Generated palette for Waybar / GTK CSS. */\n" +
            f"@define-color theme_bg {bg};\n@define-color theme_fg {fg};\n" +
            f"@define-color theme_accent {accent};\n@define-color theme_on_accent {on_accent};\n" +
            f"@define-color theme_muted {secondary};\n")


def rasi_config(theme: dict[str, str]) -> str:
    return ("/* Generated palette variables for Rofi. */\n* {\n" +
            f"  switcher-bg: {theme['background']};\n  switcher-fg: {theme['foreground']};\n" +
            f"  switcher-accent: {theme['accent']};\n  switcher-on-accent: {theme['selection_foreground']};\n" +
            f"  switcher-muted: {theme['color8']};\n}}\n")


def current_state() -> dict:
    try:
        return json.loads((RUNTIME / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def awww_set(path: Path) -> None:
    duration = max(0.1, int(CONFIG.get("transition_ms", 900)) / 1000)
    outputs = CONFIG.get("monitor", "")
    command = ["awww", "img", str(path), "--transition-type", "fade",
               "--transition-duration", str(duration)]
    if outputs:
        command.extend(["--outputs", outputs])
    ensure_awww_running()
    try:
        result = subprocess.run(command, check=False, timeout=max(8, duration + 5),
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"Could not run awww img: {exc}") from exc
    if result.returncode:
        detail = result.stderr.strip() or f"exit status {result.returncode}"
        raise RuntimeError(f"awww img failed: {detail}")


def ensure_awww_running(timeout: float = 6.0) -> None:
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        raise RuntimeError("This action needs an active Hyprland session")
    try:
        query = subprocess.run(["awww", "query"], capture_output=True, text=True,
                               timeout=0.7, check=False)
    except (OSError, subprocess.TimeoutExpired):
        query = None
    if query is not None and query.returncode == 0:
        return
    try:
        running = subprocess.run(["pgrep", "-x", "awww-daemon"], capture_output=True, check=False)
    except OSError:
        running = None
    if running is None or running.returncode != 0:
        try:
            subprocess.Popen(["awww-daemon"], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        except OSError as exc:
            raise RuntimeError(f"Could not start awww-daemon: {exc}") from exc
    wait_for_awww(timeout)


def waybar_pids() -> set[int]:
    result = subprocess.run(["hyprctl", "layers", "-j"], capture_output=True,
                            text=True, timeout=2, check=True)
    layers = json.loads(result.stdout)
    return {
        int(layer["pid"])
        for monitor in layers.values()
        for level in monitor.get("levels", {}).values()
        for layer in level
        if layer.get("namespace") == "waybar" and layer.get("pid")
    }


def restart_waybar(timeout: float = 8.0) -> str | None:
    """Start the new themed bar before stopping the previous one."""
    try:
        old_pids = waybar_pids()
        env = os.environ.copy()
        env["GTK_THEME"] = "Adwaita:dark"
        process = subprocess.Popen(["waybar"], env=env, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   start_new_session=True)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        return f"Could not start themed Waybar: {exc}"

    deadline = time.monotonic() + timeout
    new_pids: set[int] = set()
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return "The new Waybar exited before its layer appeared"
        try:
            new_pids = waybar_pids() - old_pids
        except (OSError, subprocess.SubprocessError, ValueError, json.JSONDecodeError):
            new_pids = set()
        if process.pid in new_pids or new_pids:
            break
        time.sleep(0.2)
    else:
        try:
            process.terminate()
            process.wait(timeout=1)
        except (OSError, subprocess.TimeoutExpired):
            pass
        return "The new Waybar layer did not appear; previous Waybar was left running"

    for pid in old_pids:
        if pid not in new_pids:
            try:
                os.kill(pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass
    return None


def apply_wallpaper(path: Path) -> None:
    path = path.resolve()
    if path.parent != WALLPAPERS.resolve() or not path.is_file():
        raise ValueError("Image must be a readable file in the configured wallpaper folder")
    # Prepare every output before touching the desktop.
    theme = load_theme(path)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    outputs = {
        "kitty.conf": kitty_config(theme),
        "palette.css": css_config(theme),
        "palette.rasi": rasi_config(theme),
    }
    previous = current_state()
    previous_image = Path(previous["wallpaper"]) if previous.get("wallpaper") else None
    snapshots = {}
    for name in outputs:
        target = RUNTIME / name
        snapshots[name] = target.read_text(encoding="utf-8") if target.exists() else None
    for name, content in outputs.items():
        atomic_write(RUNTIME / name, content)
    try:
        awww_set(path)
    except Exception:
        for name, old_content in snapshots.items():
            target = RUNTIME / name
            if old_content is None:
                target.unlink(missing_ok=True)
            else:
                atomic_write(target, old_content)
        if previous_image and previous_image.is_file():
            try:
                awww_set(previous_image)
            except Exception:
                pass
        raise
    # Live border colors and app refreshes only happen after wallpaper succeeded.
    try:
        subprocess.run(["hyprctl", "keyword", "general:col.active_border", f"rgba({theme['accent'][1:]}ff)"], timeout=4, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["hyprctl", "keyword", "general:col.inactive_border", f"rgba({theme['color8'][1:]}99)"], timeout=4, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        pass
    kitty = subprocess.run(["pgrep", "-x", "kitty"], capture_output=True, check=False)
    if kitty.returncode == 0:
        for pid in kitty.stdout.split():
            try:
                os.kill(int(pid), signal.SIGUSR1)
            except (ValueError, ProcessLookupError, PermissionError):
                pass
    waybar_error = restart_waybar()
    atomic_write(RUNTIME / "state.json", json.dumps({"wallpaper": str(path)}, ensure_ascii=False, indent=2) + "\n")
    if waybar_error:
        try:
            subprocess.run(["notify-send", "Wallpaper switcher", waybar_error],
                           timeout=2, check=False, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            pass


def random_wallpaper() -> Path:
    images = list_images()
    if not images:
        raise RuntimeError(f"No supported images found in {WALLPAPERS}")
    previous = current_state().get("wallpaper")
    choices = [image for image in images if str(image.resolve()) != previous]
    return random.choice(choices or images)


def restore_wallpaper() -> Path:
    images = list_images()
    if not images:
        raise RuntimeError(f"No supported images found in {WALLPAPERS}")
    saved = current_state().get("wallpaper")
    if saved:
        candidate = Path(saved)
        if candidate in images:
            return candidate
    return images[0]


def wait_for_awww(timeout: float = 6.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            result = subprocess.run(["awww", "query"], capture_output=True,
                                    text=True, timeout=0.7, check=False)
            if result.returncode == 0:
                return
        except (OSError, subprocess.TimeoutExpired):
            pass
        time.sleep(0.2)
    raise RuntimeError("awww-daemon did not become ready")


def make_thumbnail(image_path: Path) -> Path | None:
    cache = RUNTIME / "thumbnails"
    cache.mkdir(parents=True, exist_ok=True)
    stat = image_path.stat()
    identity = hashlib.sha256(str(image_path.resolve()).encode()).hexdigest()[:16]
    target = cache / f"{identity}-{stat.st_mtime_ns}-{stat.st_size}.png"
    if target.exists():
        return target
    try:
        with Image.open(image_path) as original:
            image = ImageOps.exif_transpose(original).convert("RGB")
            image.thumbnail(tuple(CONFIG.get("thumbnail_size", [240, 150])), Image.Resampling.LANCZOS)
            image.save(target, "PNG", optimize=True)
        return target
    except (OSError, ValueError):
        return None


def open_picker() -> None:
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        gi.require_version("Gdk", "4.0")
        from gi.repository import Gdk, GLib, Gtk
    except Exception as exc:
        raise RuntimeError("GTK 4 PyGObject is required to open the picker") from exc
    if not Gtk.init_check() or Gdk.Display.get_default() is None:
        raise RuntimeError("GTK could not connect to the current Wayland or X11 display")

    app = Gtk.Application(application_id="org.dotfiles.WallpaperSwitcher")
    window_box = {"window": None}
    def activate(application):
        existing = window_box["window"]
        if existing is not None:
            existing.present()
            return
        window = Gtk.ApplicationWindow(application=application, title="Wallpapers")
        window_box["window"] = window
        window.set_default_size(850, 600)
        # Keep the picker a compact, fixed-size overlay. Hyprland also blocks
        # fullscreen requests for this app ID in its window rule.
        window.set_resizable(False)
        window.set_css_classes(["wallpaper-picker"])
        provider = Gtk.CssProvider()
        provider.load_from_path(str(Path(__file__).with_name("style.css")))
        display = Gdk.Display.get_default()
        Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        outer.set_margin_top(20); outer.set_margin_bottom(17)
        outer.set_margin_start(20); outer.set_margin_end(20)
        heading = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title = Gtk.Label(label="Choose a wallpaper", xalign=0)
        title.add_css_class("title")
        subtitle = Gtk.Label(label="Wallpaper and colors update together · Esc to close", xalign=0)
        subtitle.add_css_class("subtitle")
        labels.append(title); labels.append(subtitle); heading.append(labels)
        outer.append(heading)
        scroller = Gtk.ScrolledWindow(); scroller.set_vexpand(True); scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        grid = Gtk.FlowBox(); grid.set_selection_mode(Gtk.SelectionMode.NONE); grid.set_homogeneous(True)
        grid.set_min_children_per_line(2); grid.set_max_children_per_line(int(CONFIG.get("columns", 3)))
        grid.set_row_spacing(12); grid.set_column_spacing(12)
        scroller.set_child(grid); outer.append(scroller); window.set_child(outer)
        current = current_state().get("wallpaper")
        image_paths = []
        try:
            image_paths = list_images()
        except Exception as exc:
            title.set_label(str(exc))

        def add_card(path: Path, thumbnail: Path):
            card = Gtk.Button(); card.add_css_class("wall-card")
            if str(path.resolve()) == current:
                card.add_css_class("current")
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            picture = Gtk.Picture.new_for_filename(str(thumbnail))
            picture.set_content_fit(Gtk.ContentFit.COVER); picture.set_size_request(220, 138)
            name = Gtk.Label(label=path.stem, xalign=0); name.add_css_class("wall-name")
            name.set_ellipsize(3); name.set_max_width_chars(30)
            content.append(picture); content.append(name); card.set_child(content)
            card.connect("clicked", lambda _button: choose(path))
            grid.append(card)

        def choose(path: Path):
            window.set_sensitive(False)
            def worker():
                try:
                    with runtime_lock():
                        apply_wallpaper(path)
                    GLib.idle_add(window.close)
                except Exception as exc:
                    message = str(exc)
                    def report():
                        window.set_sensitive(True)
                        subtitle.set_label(f"Could not apply: {message}")
                        return False
                    GLib.idle_add(report)
            threading.Thread(target=worker, daemon=True).start()

        def fill_cards():
            for path in image_paths:
                try:
                    load_theme(path)
                except (OSError, ValueError):
                    continue
                thumb = make_thumbnail(path)
                if thumb:
                    GLib.idle_add(add_card, path, thumb)
            return False
        threading.Thread(target=fill_cards, daemon=True).start()
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", lambda _controller, keyval, *_rest: (window.close() or True) if keyval == Gdk.KEY_Escape else False)
        window.add_controller(keys)
        def on_close(*_args):
            window_box["window"] = None
            return False
        window.connect("close-request", on_close)
        window.present()

    app.connect("activate", activate)
    app.run(["wallpaper-picker"])


def import_theme(source: Path) -> Path:
    theme = parse_kitty_theme(source)
    target = RUNTIME / "themes" / (source.stem + ".json")
    atomic_write(target, json.dumps(theme, ensure_ascii=False, indent=2) + "\n")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("picker", help="open the wallpaper picker")
    sub.add_parser("random", help="apply a random wallpaper and palette")
    sub.add_parser("restore", help="restore the saved wallpaper at desktop startup")
    imp = sub.add_parser("import-theme", help="import a Kitty color scheme as safe data")
    imp.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        ensure_runtime_palette()
        if args.command == "random":
            with runtime_lock():
                apply_wallpaper(random_wallpaper())
        elif args.command == "restore":
            with runtime_lock():
                apply_wallpaper(restore_wallpaper())
        elif args.command == "import-theme":
            print(import_theme(args.file.resolve()))
        else:
            # GTK's application ID provides single-instance activation across repeated binds.
            open_picker()
    except Exception as exc:
        print(f"wallpaper-switcher: {exc}", file=sys.stderr)
        if args.command in ("random", "restore"):
            try:
                subprocess.run(["notify-send", "Wallpaper switcher", str(exc)],
                               timeout=2, check=False, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
            except (OSError, subprocess.TimeoutExpired):
                pass
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
