#!/usr/bin/env python3
"""Transparent PipeWire audio visualizer layer for Hyprland."""
from __future__ import annotations

import fcntl
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GtkLayerShell', '0.1')
from gi.repository import Gtk, Gdk, GLib, GtkLayerShell
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = ROOT / '.wallpaper-theme'
STATE = RUNTIME / 'visualizer.json'
PID = RUNTIME / 'visualizer.pid'
READY = RUNTIME / 'visualizer.ready'
LOCK = RUNTIME / 'visualizer.lock'
BAR_COUNT = 72
SAMPLE_RATE = 24000
_color_cache = ('#68d7ff', -1)


def read_state():
    try:
        value = json.loads(STATE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        value = {}
    return {
        'enabled': bool(value.get('enabled', False)),
        'style': value.get('style') if value.get('style') in ('pixel', 'ascii') else 'pixel',
        'position': value.get('position') if value.get('position') in ('top', 'bottom') else 'bottom',
    }


def write_state(value):
    RUNTIME.mkdir(parents=True, exist_ok=True)
    temp = STATE.with_suffix('.tmp')
    temp.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    os.replace(temp, STATE)


def locked_pid():
    """Find the process holding the layer lock, including older runs without a PID file."""
    try:
        st = LOCK.stat()
        target = (os.major(st.st_dev), os.minor(st.st_dev), st.st_ino)
        for line in Path('/proc/locks').read_text(encoding='ascii').splitlines():
            fields = line.split()
            if len(fields) < 6 or fields[1] != 'FLOCK':
                continue
            dev_major, dev_minor, inode = fields[5].split(':')
            if (int(dev_major, 16), int(dev_minor, 16), int(inode)) == target:
                return int(fields[4])
    except (OSError, ValueError, IndexError):
        pass
    try:
        return int(LOCK.read_text(encoding='ascii').strip())
    except (OSError, ValueError):
        return None


def visualizer_pid():
    try:
        pid = int(PID.read_text(encoding='ascii').strip())
        if b'visualizer.py' in Path(f'/proc/{pid}/cmdline').read_bytes():
            return pid
    except (OSError, ValueError):
        pass
    pid = locked_pid()
    if pid:
        try:
            if b'visualizer.py' in Path(f'/proc/{pid}/cmdline').read_bytes():
                return pid
        except OSError:
            pass
    return None


def ensure_running():
    RUNTIME.mkdir(parents=True, exist_ok=True)
    pid = visualizer_pid()
    if pid:
        try:
            os.kill(pid, 0)
        except (OSError, ValueError):
            pid = None
        if pid:
            deadline = time.monotonic() + 2.5
            while time.monotonic() < deadline:
                try:
                    if READY.read_text(encoding='ascii').strip() == str(pid):
                        return
                    os.kill(pid, 0)
                except (OSError, ValueError):
                    pid = None
                    break
                time.sleep(.05)
            if pid:
                raise RuntimeError(f'Audio visualizer process {pid} is running but did not create its layer')
    PID.unlink(missing_ok=True)
    READY.unlink(missing_ok=True)
    log = (RUNTIME / 'visualizer.log').open('a', encoding='utf-8')
    process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), 'run'],
                               stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                               start_new_session=True)
    deadline = time.monotonic() + 2.5
    while time.monotonic() < deadline:
        try:
            pid = int(PID.read_text(encoding='ascii').strip())
            os.kill(pid, 0)
            if READY.read_text(encoding='ascii').strip() == str(pid):
                return
        except (OSError, ValueError):
            if process.poll() is not None:
                break
            time.sleep(.05)
    PID.unlink(missing_ok=True)
    try:
        details = (RUNTIME / 'visualizer.log').read_text(encoding='utf-8')[-1200:].strip()
    except OSError:
        details = ''
    raise RuntimeError(details or 'GTK visualizer did not start')


class Capture:
    def __init__(self):
        self.lock = threading.Lock()
        self.levels = np.zeros(BAR_COUNT, dtype=float)
        self.proc = None
        self.running = True
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        while self.running:
            try:
                self.proc = subprocess.Popen(
                    ['parec', '--raw', '--format=s16le', f'--rate={SAMPLE_RATE}',
                     '--channels=1', '--latency-msec=50', '--device=' + self.monitor_device()],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
                while self.running and self.proc.poll() is None:
                    data = self.proc.stdout.read(4096)
                    if len(data) < 2048:
                        continue
                    samples = np.frombuffer(data[:4096], dtype='<i2').astype(float) / 32768.0
                    spectrum = np.abs(np.fft.rfft(samples * np.hanning(len(samples))))
                    edges = np.geomspace(2, max(3, len(spectrum)), BAR_COUNT + 1).astype(int)
                    bands = np.array([spectrum[edges[i]:max(edges[i] + 1, edges[i + 1])].mean()
                                      for i in range(BAR_COUNT)])
                    bands = np.clip(np.log1p(bands * 100) / 4.2, 0, 1)
                    with self.lock:
                        self.levels = np.maximum(bands, self.levels * 0.82)
            except (OSError, ValueError):
                time.sleep(1)
            finally:
                if self.proc and self.proc.poll() is None:
                    self.proc.terminate()
                self.proc = None

    @staticmethod
    def monitor_device():
        try:
            sink = subprocess.run(['pactl', 'get-default-sink'], capture_output=True,
                                  text=True, timeout=1, check=False).stdout.strip()
            if sink:
                return sink + '.monitor'
        except (OSError, subprocess.TimeoutExpired):
            pass
        return '@DEFAULT_MONITOR@'

    def get(self):
        with self.lock:
            self.levels *= 0.91
            return self.levels.copy()

    def stop(self):
        self.running = False
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()


def visual_color():
    global _color_cache
    palette_path = RUNTIME / 'palette.css'
    try:
        modified = palette_path.stat().st_mtime_ns
    except OSError:
        modified = 0
    if _color_cache[1] == modified:
        return _color_cache[0]
    values = {}
    try:
        for line in palette_path.read_text(encoding='utf-8').splitlines():
            parts = line.rstrip(';').split()
            if len(parts) == 3 and parts[0] == '@define-color':
                values[parts[1]] = parts[2]
    except OSError:
        pass
    accent = values.get('theme_accent', '#68d7ff')
    foreground = values.get('theme_fg', '#f2f2f5')
    background = values.get('theme_bg', '#17131e')
    def lum(color):
        try:
            rgb = [int(color[i:i+2], 16) / 255 for i in (1, 3, 5)]
            rgb = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in rgb]
            return .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]
        except (ValueError, IndexError):
            return .1
    bg = lum(background)
    contrast = lambda color: (max(bg, lum(color)) + .05) / (min(bg, lum(color)) + .05)
    _color_cache = (accent if contrast(accent) >= 3 else foreground, modified)
    return _color_cache[0]


class Visualizer(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='org.archmiku.AudioVisualizer', flags=0)
        self.capture = Capture()
        self.state = read_state()
        self.closed = False

    def do_activate(self):
        self.window = Gtk.ApplicationWindow(application=self, title='Audio visualizer')
        self.window.set_decorated(False)
        self.window.set_app_paintable(True)
        visual = self.window.get_screen().get_rgba_visual()
        if visual:
            self.window.set_visual(visual)
        self.window.set_default_size(0, 126)
        GtkLayerShell.init_for_window(self.window)
        GtkLayerShell.set_namespace(self.window, 'arch-miku-visualizer')
        GtkLayerShell.set_layer(self.window, GtkLayerShell.Layer.BOTTOM)
        GtkLayerShell.set_anchor(self.window, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_anchor(self.window, GtkLayerShell.Edge.RIGHT, True)
        self.area = Gtk.DrawingArea()
        self.area.connect('draw', self.draw)
        self.window.add(self.area)
        self.window.connect('realize', self.no_input)
        self.window.connect('destroy', self.cleanup)
        # Layer-shell anchors must be configured before the window is mapped.
        self.apply_position()
        self.window.show_all()
        self.apply_visibility()
        READY.write_text(f'{os.getpid()}\n', encoding='ascii')
        GLib.timeout_add(33, self.frame)
        GLib.timeout_add(200, self.check_state)

    def no_input(self, *_):
        GtkLayerShell.set_keyboard_mode(self.window, GtkLayerShell.KeyboardMode.NONE)
        try:
            import cairo
            self.window.get_window().input_shape_combine_region(cairo.Region(), 0, 0)
        except (AttributeError, TypeError):
            pass

    def apply_position(self):
        top = self.state['position'] == 'top'
        GtkLayerShell.set_anchor(self.window, GtkLayerShell.Edge.TOP, top)
        GtkLayerShell.set_anchor(self.window, GtkLayerShell.Edge.BOTTOM, not top)
        GtkLayerShell.set_exclusive_zone(self.window, -1)
        self.window.set_default_size(0, 126)

    def apply_visibility(self):
        if self.state['enabled']:
            self.window.show_all()
        else:
            self.window.hide()

    def check_state(self):
        latest = read_state()
        if latest != self.state:
            old_position = self.state['position']
            self.state = latest
            if old_position != latest['position']:
                self.apply_position()
            self.apply_visibility()
        return GLib.SOURCE_CONTINUE

    def frame(self):
        if self.state['enabled']:
            self.area.queue_draw()
        return GLib.SOURCE_CONTINUE

    def draw(self, _area, cr):
        width = self.area.get_allocated_width()
        height = self.area.get_allocated_height()
        import cairo
        cr.save()
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.paint()
        cr.restore()
        bars = self.capture.get()
        color = visual_color()
        cr.set_source_rgba(int(color[1:3], 16)/255, int(color[3:5], 16)/255,
                           int(color[5:7], 16)/255, .88)
        cell = width / BAR_COUNT
        from_bottom = self.state['position'] == 'bottom'
        if self.state['style'] == 'ascii':
            cr.select_font_face('monospace', 0, 0)
            cr.set_font_size(17)
            glyphs = ' .:-=+*#%@'
            for i, level in enumerate(bars):
                count = round(level * 9)
                if count:
                    cr.move_to(i * cell, height - 12 if from_bottom else 24)
                    cr.show_text(glyphs[count])
        else:
            segments = 10
            gap = 2
            bar_width = max(2, cell - gap)
            for i, level in enumerate(bars):
                lit = round(level * segments)
                for row in range(lit):
                    y = height - 10 - (row + 1) * 10 if from_bottom else 10 + row * 10
                    cr.rectangle(i * cell + gap / 2, y, bar_width, 7)
            cr.fill()
        return False

    def cleanup(self, *_):
        if not self.closed:
            self.closed = True
            self.capture.stop()
            for path in (PID, READY):
                try:
                    if path.read_text(encoding='ascii').strip() == str(os.getpid()):
                        path.unlink(missing_ok=True)
                except OSError:
                    pass


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else 'toggle'
    state = read_state()
    if command == 'run':
        RUNTIME.mkdir(parents=True, exist_ok=True)
        lock = LOCK.open('r+') if LOCK.exists() else LOCK.open('w+')
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError(f'Audio visualizer is already running (PID {locked_pid() or "unknown"})')
        lock.seek(0)
        lock.truncate()
        lock.write(f'{os.getpid()}\n')
        lock.flush()
        PID.write_text(f'{os.getpid()}\n', encoding='ascii')
        gtk_ready, _argv = Gtk.init_check()
        if not gtk_ready:
            display = os.environ.get('WAYLAND_DISPLAY') or os.environ.get('DISPLAY') or '(unset)'
            PID.unlink(missing_ok=True)
            raise RuntimeError(f'GTK 3 could not connect to display {display}')
        app = Visualizer()
        def stop(*_):
            app.capture.stop()
            GLib.idle_add(app.quit)
        signal.signal(signal.SIGTERM, stop)
        return app.run(['visualizer'])
    if command == 'restore':
        if state['enabled']:
            ensure_running()
    elif command in ('enable', 'disable'):
        state['enabled'] = command == 'enable'
        write_state(state)
        if state['enabled']:
            ensure_running()
        else:
            pid = visualizer_pid()
            if pid:
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                deadline = time.monotonic() + 1.5
                while time.monotonic() < deadline and locked_pid() == pid:
                    time.sleep(.05)
    elif command == 'toggle':
        state['enabled'] = not state['enabled']
        write_state(state)
        if state['enabled']:
            ensure_running()
        else:
            try:
                os.kill(int(PID.read_text()), signal.SIGTERM)
            except (OSError, ValueError):
                pass
            PID.unlink(missing_ok=True)
    elif command == 'style':
        state['style'] = 'ascii' if state['style'] == 'pixel' else 'pixel'
        write_state(state)
        if state['enabled']:
            ensure_running()
    elif command == 'position':
        state['position'] = 'top' if state['position'] == 'bottom' else 'bottom'
        write_state(state)
        if state['enabled']:
            ensure_running()
    else:
        print('Usage: visualizer.py [enable|disable|toggle|style|position]', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
