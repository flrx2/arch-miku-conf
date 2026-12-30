#!/usr/bin/env python3
"""Wallpaper-picker controller for the bundled Kwybars Wayland visualizer."""
from __future__ import annotations

import fcntl
import colorsys
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = ROOT / '.wallpaper-theme'
STATE = RUNTIME / 'visualizer.json'
CONFIG = RUNTIME / 'kwybars.toml'
PID = RUNTIME / 'visualizer.pid'
LOCK = RUNTIME / 'visualizer-controller.lock'
LOG = RUNTIME / 'visualizer.log'
VENDORED_KWYBARS = Path(__file__).parent / 'vendor/kwybars/kwybars'


def read_state():
    try:
        value = json.loads(STATE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        value = {}
    return {'enabled': bool(value.get('enabled', False))}


def write_state(value):
    RUNTIME.mkdir(parents=True, exist_ok=True)
    temp = STATE.with_suffix('.tmp')
    temp.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    os.replace(temp, STATE)


@contextmanager
def controller_lock():
    RUNTIME.mkdir(parents=True, exist_ok=True)
    with LOCK.open('w', encoding='utf-8') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        yield


def color_from_wallpaper():
    values = {}
    try:
        for line in (RUNTIME / 'palette.css').read_text(encoding='utf-8').splitlines():
            parts = line.rstrip(';').split()
            if len(parts) == 3 and parts[0] == '@define-color' and parts[1] in ('theme_accent', 'theme_fg'):
                values[parts[1]] = parts[2]

        from PIL import Image, ImageOps
        wallpaper = json.loads((RUNTIME / 'state.json').read_text(encoding='utf-8')).get('wallpaper')
        if wallpaper:
            with Image.open(wallpaper) as source:
                image = ImageOps.exif_transpose(source).convert('RGB')
                image.thumbnail((64, 64))
                image = image.crop((0, image.height // 4, image.width, image.height))
                pixels = list(image.getdata())
            avg = tuple(sum(pixel[channel] for pixel in pixels) / max(1, len(pixels)) for channel in range(3))
            channels = [v / 255 for v in avg]
            linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels]
            background_lum = .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]
        else:
            background_lum = 0.15
    except (OSError, ValueError, ZeroDivisionError):
        background_lum = 0.15

    def luminance(rgb):
        channels = [v / 255 for v in rgb]
        linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels]
        return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]

    def contrast(rgb):
        foreground_lum = luminance(rgb)
        return (max(background_lum, foreground_lum) + .05) / (min(background_lum, foreground_lum) + .05)

    accent = values.get('theme_accent', '#66cdf5')
    base = tuple(int(accent[i:i + 2], 16) for i in (1, 3, 5))
    if contrast(base) >= 3.2:
        return accent

    hue, lightness, saturation = colorsys.rgb_to_hls(*(channel / 255 for channel in base))
    candidates = []
    for step in range(101):
        adjusted_lightness = step / 100
        candidate = tuple(round(channel * 255) for channel in
                          colorsys.hls_to_rgb(hue, adjusted_lightness, saturation))
        if contrast(candidate) >= 3.2:
            candidates.append((abs(adjusted_lightness - lightness), candidate))
    if candidates:
        adjusted = min(candidates, key=lambda item: item[0])[1]
        return '#%02x%02x%02x' % adjusted

    return '#ffffff' if background_lum < 0.5 else '#090b10'


def write_kwybars_config(state):
    color = color_from_wallpaper()
    red, green, blue = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    config = f'''# Generated from the active Arch Miku wallpaper palette.
[overlay]
show_on = "primary"
layer = "bottom"
exclusive_zone = "ignore"
position = "bottom"
full_length = true
height = 480
anchor_margin = 0
margin_left = 0
margin_right = 0
margin_top = 0
margin_bottom = 0

[visualizer]
layout = "line"
grow_from = "edge"
bars = 128
bar_order = "low_to_high"
bar_width = 14
gap = 6
segmented_bars = true
segment_length = 11
segment_gap = 4
bar_corner_radius = 0
framerate = 60
color_mode = "gradient"
gradient_direction = "vertical"
color_rgba = "rgba({red}, {green}, {blue}, 0.80)"
color2_rgba = "rgba({red}, {green}, {blue}, 0.60)"

[activity]
threshold = 0.012
activate_delay_ms = 100
deactivate_delay_ms = 0

[audio]
sensitivity = 1.0
auto_sensitivity = true
smoothing = 0.68
'''
    temp = CONFIG.with_suffix('.tmp')
    temp.write_text(config, encoding='utf-8')
    os.replace(temp, CONFIG)


def kwybars_path():
    installed = shutil.which('kwybars')
    if installed:
        return installed
    if VENDORED_KWYBARS.is_file() and os.access(VENDORED_KWYBARS, os.X_OK):
        return str(VENDORED_KWYBARS)
    raise RuntimeError('Kwybars executable is missing')


def process_is_running(pid):
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ValueError):
        return False


def process_matches_backend(pid):
    try:
        command = Path(f'/proc/{pid}/cmdline').read_bytes()
    except OSError:
        return False
    return b'kwybars' in command


def stop_running():
    try:
        pid = int(PID.read_text(encoding='ascii').strip())
    except (OSError, ValueError):
        PID.unlink(missing_ok=True)
        return
    if process_is_running(pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline and process_is_running(pid):
            time.sleep(.05)
        if process_is_running(pid):
            os.kill(pid, signal.SIGKILL)
    PID.unlink(missing_ok=True)


def start_running(state):
    RUNTIME.mkdir(parents=True, exist_ok=True)
    write_kwybars_config(state)
    stop_running()
    command = [kwybars_path(), '--config', str(CONFIG)]
    with LOG.open('a', encoding='utf-8') as log:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log,
                                   stderr=log, start_new_session=True)
    PID.write_text(f'{process.pid}\n', encoding='ascii')
    time.sleep(.35)
    if process.poll() is not None:
        PID.unlink(missing_ok=True)
        try:
            details = LOG.read_text(encoding='utf-8')[-1800:].strip()
        except OSError:
            details = ''
        raise RuntimeError(details or f'Visualizer exited with status {process.returncode}')


def refresh(state):
    write_kwybars_config(state)
    if not state['enabled']:
        return
    try:
        pid = int(PID.read_text(encoding='ascii').strip())
    except (OSError, ValueError):
        start_running(state)
        return
    if not process_is_running(pid) or not process_matches_backend(pid):
        PID.unlink(missing_ok=True)
        start_running(state)
        return
    # Kwybars reloads this TOML file while it is running.


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else 'toggle'
    state = read_state()
    if command == 'status':
        print(json.dumps({**state, 'pid': PID.read_text(encoding='ascii').strip()
                          if PID.exists() else None,
                          'kwybars': kwybars_path()}, ensure_ascii=False))
        return 0
    if command == 'run':
        state['enabled'] = True
        with controller_lock():
            write_state(state)
            start_running(state)
        while process_is_running(int(PID.read_text(encoding='ascii').strip())):
            time.sleep(1)
        return 0
    with controller_lock():
        if command == 'toggle':
            state['enabled'] = not state['enabled']
        elif command in ('enable', 'disable'):
            state['enabled'] = command == 'enable'
        elif command == 'refresh':
            pass
        elif command != 'restore':
            print('Usage: visualizer.py [enable|disable|toggle|refresh|restore|status]',
                  file=sys.stderr)
            return 2
        write_state(state)
        if command == 'restore' and not state['enabled']:
            return 0
        if state['enabled']:
            refresh(state)
        else:
            stop_running()
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(f'wallpaper-visualizer: {exc}', file=sys.stderr)
        sys.exit(1)
