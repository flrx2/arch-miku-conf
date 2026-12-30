#!/usr/bin/env python3
"""Small pixel Miku and brief track-change cover for the Hyprland desktop."""
from __future__ import annotations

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
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PALETTE = ROOT.parent / '.wallpaper-theme' / 'palette.css'
CACHE = Path(os.environ.get('XDG_CACHE_HOME', str(Path.home() / '.cache'))) / 'ricekit' / 'companion'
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
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / 'miku.png'
    rgb = tuple(int(accent[i:i + 2], 16) for i in (1, 3, 5))
    image = Image.new('RGBA', (32, 40), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    dark = (28, 35, 52, 255)
    skin = (247, 209, 190, 255)
    white = (235, 240, 244, 255)
    shade = tuple(round(channel * .72) for channel in rgb) + (255,)
    # Twin tails, hair, headphones, face and a compact tie: all hard pixel edges.
    draw.polygon([(7, 8), (2, 5), (1, 10), (3, 20), (7, 27), (10, 25), (8, 17)], fill=rgb)
    draw.polygon([(24, 8), (29, 5), (31, 10), (29, 21), (25, 27), (22, 25), (24, 17)], fill=rgb)
    draw.rectangle((5, 7, 8, 13), fill=dark); draw.rectangle((24, 7, 27, 13), fill=dark)
    draw.rectangle((9, 6, 22, 22), fill=skin)
    draw.rectangle((8, 5, 23, 10), fill=rgb)
    draw.polygon([(8, 9), (13, 8), (15, 13), (12, 12), (10, 15)], fill=rgb)
    draw.polygon([(23, 9), (18, 8), (16, 13), (19, 12), (22, 15)], fill=shade)
    draw.rectangle((12, 14, 13, 16), fill=dark); draw.rectangle((19, 14, 20, 16), fill=dark)
    draw.rectangle((13, 19, 19, 20), fill=(198, 139, 138, 255))
    draw.polygon([(10, 22), (21, 22), (25, 27), (24, 37), (7, 37), (6, 27)], fill=white)
    draw.polygon([(14, 23), (18, 23), (19, 32), (16, 35), (13, 32)], fill=rgb)
    draw.rectangle((5, 27, 8, 34), fill=dark); draw.rectangle((23, 27, 26, 34), fill=dark)
    image.resize((128, 160), Image.Resampling.NEAREST).save(path)
    return str(path)


class Companion(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='org.ricekit.MikuCompanion', flags=0)
        self.last_track = None
        self.art_jobs = set()
        self.last_accent = None
        self.current_art = ''
        self.card_token = 0

    def do_activate(self):
        self.window = Gtk.ApplicationWindow(application=self, title='Miku Companion')
        self.window.set_decorated(False)
        self.window.set_resizable(False)
        self.window.set_accept_focus(False)
        self.window.set_app_paintable(True)
        screen = Gdk.Screen.get_default()
        if screen.get_rgba_visual():
            self.window.set_visual(screen.get_rgba_visual())
        GtkLayerShell.init_for_window(self.window)
        GtkLayerShell.set_namespace(self.window, 'miku-companion')
        GtkLayerShell.set_layer(self.window, GtkLayerShell.Layer.TOP)
        for edge in (GtkLayerShell.Edge.RIGHT, GtkLayerShell.Edge.BOTTOM):
            GtkLayerShell.set_anchor(self.window, edge, True)
        GtkLayerShell.set_margin(self.window, GtkLayerShell.Edge.RIGHT, 16)
        GtkLayerShell.set_margin(self.window, GtkLayerShell.Edge.BOTTOM, 14)
        GtkLayerShell.set_exclusive_zone(self.window, -1)
        GtkLayerShell.set_keyboard_mode(self.window, GtkLayerShell.KeyboardMode.NONE)

        self.stack = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.stack.set_halign(Gtk.Align.END)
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
        self.card.set_no_show_all(True)
        self.stack.pack_start(self.card, False, False, 0)
        self.miku = Gtk.Image()
        self.stack.pack_start(self.miku, False, False, 0)
        self.window.add(self.stack)
        self.provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.update_palette()
        self.window.show_all()
        self.window.get_window().input_shape_combine_region(cairo.Region(), 0, 0)
        self.card.hide()
        GLib.timeout_add(1500, self.check_palette)
        threading.Thread(target=self.watch_tracks, daemon=True).start()

    def update_palette(self):
        accent = theme_accent()
        if accent == self.last_accent:
            return
        self.last_accent = accent
        sprite = make_miku(accent)
        self.miku.set_from_file(sprite)
        self.provider.load_from_data((f'''
            window {{ background: transparent; }}
            #track-card {{ background: rgba(23, 19, 30, 0.94); border-left: 2px solid {accent}; padding: 6px; color: #eeeaf2; }}
            #track-card .subtle {{ color: rgba(238, 234, 242, 0.66); font-size: 11px; }}
        ''').encode())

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
            self.cover.set_from_file(make_miku(self.last_accent or '#66cdf5'))
        if announce:
            self.card_token += 1
            token = self.card_token
            self.card.show_all()
            self.card.set_opacity(1.0)
            GLib.timeout_add(4800, self.hide_card, token)
        return GLib.SOURCE_REMOVE

    def hide_card(self, token):
        if token == self.card_token:
            self.card.hide()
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
