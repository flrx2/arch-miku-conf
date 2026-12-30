#!/usr/bin/env python3
"""Small pixel Miku and brief track-change cover for the Hyprland desktop."""
from __future__ import annotations

import colorsys
import hashlib
import os
import re
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

import cairo
import gi
gi.require_version('Gdk', '3.0')
gi.require_version('GdkPixbuf', '2.0')
gi.require_version('Gtk', '3.0')
gi.require_version('Pango', '1.0')
gi.require_version('GtkLayerShell', '0.1')
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, GtkLayerShell, Pango
from PIL import Image

ROOT = Path(__file__).resolve().parent
PALETTE = ROOT.parent / '.wallpaper-theme' / 'palette.css'
CACHE = Path(os.environ.get('XDG_CACHE_HOME', str(Path.home() / '.cache'))) / 'ricekit' / 'companion'
SPRITE = ROOT / 'assets' / 'companion' / 'miku.png'
SEPARATOR = '\x1f'


def call(*args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=1.5, check=False)
        return result.stdout.strip() if result.returncode == 0 else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''


def theme_accent():
    try:
        text = PALETTE.read_text(encoding='utf-8')
    except OSError:
        return '#66cdf5'
    match = re.search(r'@define-color theme_accent (#[0-9a-fA-F]{6});', text)
    return match.group(1) if match else '#66cdf5'


def make_miku(accent):
    if not SPRITE.is_file():
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"miku-{accent.lstrip('#').lower()}.png"
    if path.exists():
        return str(path)
    target_hue, target_saturation, target_value = colorsys.rgb_to_hsv(
        *(int(accent[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    image = Image.open(SPRITE).convert('RGBA')
    pixels = []
    for red, green, blue, alpha in image.getdata():
        hue, saturation, value = colorsys.rgb_to_hsv(red / 255, green / 255, blue / 255)
        if alpha and 0.42 <= hue <= 0.60 and saturation > 0.28:
            # Keep the artist's pixel shading while shifting the turquoise hair to the wallpaper accent.
            hue = target_hue
            saturation = min(0.95, max(0.35, saturation * max(0.65, target_saturation)))
            value = min(1.0, value * (0.72 + 0.28 * target_value))
            red, green, blue = (round(channel * 255) for channel in
                                colorsys.hsv_to_rgb(hue, saturation, value))
        pixels.append((red, green, blue, alpha))
    image.putdata(pixels)
    image.save(path)
    return str(path)


class Companion(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='org.ricekit.MikuCompanion', flags=0)
        self.last_track = None
        self.art_jobs = set()
        self.last_accent = None
        self.current_art = ''
        self.card_token = 0
        self.card_transition = 0
        self.palette_transition = 0

    def do_activate(self):
        self.miku_window = self.make_layer_window('miku-companion', GtkLayerShell.Layer.BOTTOM, 14)
        self.miku_overlay = Gtk.Overlay()
        self.miku_front = Gtk.Image()
        self.miku_back = Gtk.Image()
        self.miku_overlay.add(self.miku_front)
        self.miku_overlay.add_overlay(self.miku_back)
        self.miku_window.add(self.miku_overlay)

        self.window = self.make_layer_window('miku-track-card', GtkLayerShell.Layer.TOP, 172)
        self.card = Gtk.Box(spacing=9)
        self.card.set_name('track-card')
        self.card.set_margin_start(5); self.card.set_margin_end(8)
        self.cover = Gtk.Image()
        self.cover.set_size_request(62, 62)
        self.card.pack_start(self.cover, False, False, 0)
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        info.set_valign(Gtk.Align.CENTER)
        self.title = Gtk.Label(xalign=0)
        self.title.set_max_width_chars(22)
        self.title.set_ellipsize(Pango.EllipsizeMode.END)
        self.artist = Gtk.Label(xalign=0)
        self.artist.set_max_width_chars(22)
        self.artist.set_ellipsize(Pango.EllipsizeMode.END)
        self.artist.get_style_context().add_class('subtle')
        info.pack_start(self.title, False, False, 0)
        info.pack_start(self.artist, False, False, 0)
        self.card.pack_start(info, False, False, 0)
        self.window.add(self.card)
        self.provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.update_palette()
        self.miku_window.show_all()
        self.miku_window.get_window().input_shape_combine_region(cairo.Region(), 0, 0)
        self.window.show_all()
        self.window.get_window().input_shape_combine_region(cairo.Region(), 0, 0)
        self.window.hide()
        GLib.timeout_add(1500, self.check_palette)
        threading.Thread(target=self.watch_tracks, daemon=True).start()

    def make_layer_window(self, namespace, layer, bottom_margin):
        window = Gtk.ApplicationWindow(application=self, title=namespace)
        window.set_decorated(False)
        window.set_resizable(False)
        window.set_accept_focus(False)
        window.set_app_paintable(True)
        screen = Gdk.Screen.get_default()
        if screen.get_rgba_visual():
            window.set_visual(screen.get_rgba_visual())
        GtkLayerShell.init_for_window(window)
        GtkLayerShell.set_namespace(window, namespace)
        GtkLayerShell.set_layer(window, layer)
        for edge in (GtkLayerShell.Edge.RIGHT, GtkLayerShell.Edge.BOTTOM):
            GtkLayerShell.set_anchor(window, edge, True)
        GtkLayerShell.set_margin(window, GtkLayerShell.Edge.RIGHT, 16)
        GtkLayerShell.set_margin(window, GtkLayerShell.Edge.BOTTOM, bottom_margin)
        GtkLayerShell.set_exclusive_zone(window, -1)
        GtkLayerShell.set_keyboard_mode(window, GtkLayerShell.KeyboardMode.NONE)
        return window

    def update_palette(self):
        accent = theme_accent()
        if accent == self.last_accent:
            return
        self.last_accent = accent
        sprite = make_miku(accent)
        if sprite:
            self.transition_miku(sprite)
        self.provider.load_from_data((f'''
            window {{ background: transparent; }}
            #track-card {{ background: rgba(23, 19, 30, 0.82); border-left: 2px solid {accent}; padding: 6px; color: #eeeaf2; }}
            #track-card .subtle {{ color: rgba(238, 234, 242, 0.66); font-size: 11px; }}
        ''').encode())

    def transition_miku(self, sprite):
        if not self.miku_front.get_storage_type():
            self.miku_front.set_from_file(sprite)
            self.miku_front.set_opacity(0.76)
            self.miku_back.set_opacity(0.0)
            return
        if self.palette_transition:
            GLib.source_remove(self.palette_transition)
        if self.miku_back.get_opacity() > self.miku_front.get_opacity():
            self.miku_front, self.miku_back = self.miku_back, self.miku_front
        self.miku_back.set_from_file(sprite)
        self.miku_front.set_opacity(0.76)
        self.miku_back.set_opacity(0.0)
        started = time.monotonic()
        duration = 0.9

        def frame():
            progress = min(1.0, (time.monotonic() - started) / duration)
            self.miku_front.set_opacity(0.76 * (1.0 - progress))
            self.miku_back.set_opacity(0.76 * progress)
            if progress < 1.0:
                return GLib.SOURCE_CONTINUE
            old_front = self.miku_front
            self.miku_front, self.miku_back = self.miku_back, old_front
            self.miku_front.set_opacity(0.76)
            self.miku_back.set_opacity(0.0)
            self.palette_transition = 0
            return GLib.SOURCE_REMOVE

        self.palette_transition = GLib.timeout_add(16, frame)

    def check_palette(self):
        self.update_palette()
        return GLib.SOURCE_CONTINUE

    def watch_tracks(self):
        while True:
            names = call('playerctl', '-l').splitlines()
            player = next((name for name in names if 'tauon' in name.lower()), None)
            data = None
            if player:
                template = SEPARATOR.join('{{' + key + '}}' for key in
                                          ('xesam:title', 'xesam:artist', 'mpris:artUrl'))
                values = call('playerctl', '-p', player, 'metadata', '--format', template).split(SEPARATOR)
                if len(values) == 3 and values[0]:
                    data = (player, *values)
            if data:
                identity = tuple(data)
                if identity != self.last_track:
                    self.last_track = identity
                    GLib.idle_add(self.show_track, data, True)
            else:
                self.last_track = None
            time.sleep(1.0)

    def show_track(self, data, announce):
        _player, title, artist, art = data
        self.title.set_text(title or 'Без названия')
        self.artist.set_text(artist or '')
        self.current_art = art
        if art:
            self.load_cover(art)
        else:
            sprite = make_miku(self.last_accent or '#66cdf5')
            if sprite:
                self.cover.set_from_file(sprite)
            else:
                self.cover.clear()
        if announce:
            self.card_token += 1
            token = self.card_token
            self.card.show_all()
            self.window.show_all()
            self.window.set_opacity(0.0)
            self.animate_card_opacity(0.88, 0.48, token)
            GLib.timeout_add(4600, self.fade_card, token)
        return GLib.SOURCE_REMOVE

    def animate_card_opacity(self, target, duration, token, hide_when_done=False):
        if self.card_transition:
            GLib.source_remove(self.card_transition)
        start = self.window.get_opacity()
        started = time.monotonic()

        def frame():
            if token != self.card_token:
                self.card_transition = 0
                return GLib.SOURCE_REMOVE
            progress = min(1.0, (time.monotonic() - started) / duration)
            eased = progress * progress * (3.0 - 2.0 * progress)
            self.window.set_opacity(start + (target - start) * eased)
            if progress < 1.0:
                return GLib.SOURCE_CONTINUE
            self.card_transition = 0
            if hide_when_done:
                self.window.hide()
            return GLib.SOURCE_REMOVE

        self.card_transition = GLib.timeout_add(16, frame)

    def fade_card(self, token):
        if token == self.card_token:
            self.animate_card_opacity(0.0, 0.72, token, hide_when_done=True)
        return GLib.SOURCE_REMOVE

    def load_cover(self, uri):
        if uri in self.art_jobs:
            return
        parsed = urllib.parse.urlparse(uri)
        if parsed.scheme == 'file':
            path = urllib.parse.unquote(parsed.path)
            if Path(path).is_file():
                self.set_cover(path)
            return
        if parsed.scheme not in ('http', 'https'):
            return
        self.art_jobs.add(uri)
        threading.Thread(target=self.fetch_cover, args=(uri,), daemon=True).start()

    def fetch_cover(self, uri):
        try:
            CACHE.mkdir(parents=True, exist_ok=True)
            path = CACHE / (hashlib.sha256(uri.encode()).hexdigest() + '.img')
            if not path.exists():
                request = urllib.request.Request(uri, headers={'User-Agent': 'RiceKit/1.0'})
                with urllib.request.urlopen(request, timeout=4) as response:
                    data = response.read(8 * 1024 * 1024 + 1)
                if len(data) <= 8 * 1024 * 1024:
                    path.write_bytes(data)
            if path.is_file():
                GLib.idle_add(self.apply_cover_if_current, uri, str(path))
        except Exception:
            pass
        finally:
            self.art_jobs.discard(uri)

    def set_cover(self, path):
        try:
            self.cover.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 62, 62, True))
        except Exception:
            pass
        return GLib.SOURCE_REMOVE

    def apply_cover_if_current(self, uri, path):
        if uri == self.current_art:
            self.set_cover(path)
        return GLib.SOURCE_REMOVE


if __name__ == '__main__':
    raise SystemExit(Companion().run([__file__]))
