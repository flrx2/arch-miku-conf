#!/usr/bin/env python3
"""RiceKit anchored audio and MPRIS popovers for GTK 3 / Hyprland."""
from __future__ import annotations
import hashlib, json, os, re, subprocess, sys, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import gi
gi.require_version('Gtk','3.0'); gi.require_version('Gdk','3.0'); gi.require_version('GtkLayerShell','0.1'); gi.require_version('Pango','1.0')
from gi.repository import Gtk, Gdk, GLib, GtkLayerShell, GdkPixbuf, Pango

ROOT=Path(__file__).resolve().parent
PALETTE=ROOT.parent/'.wallpaper-theme/palette.css'
CSS=ROOT/'shared/theme/style.css'
CFG=json.loads((ROOT/'config/config.json').read_text())

def call(*args,timeout=.8):
    try: return subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=timeout,check=False)
    except (OSError,subprocess.TimeoutExpired): return None

def async_call(*args):
    threading.Thread(target=call,args=args,daemon=True).start()

def json_cmd(*args):
    p=call(*args)
    if not p or p.returncode: return []
    try: return json.loads(p.stdout)
    except ValueError: return []

def add(box,widget,expand=False): box.pack_start(widget,expand,expand,0)
def label(text,css=None):
    w=Gtk.Label(label=text,xalign=0); w.set_line_wrap(True); w.set_max_width_chars(40); w.set_ellipsize(Pango.EllipsizeMode.END)
    if css: w.get_style_context().add_class(css)
    return w

def card():
    b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=7); b.get_style_context().add_class('rk-card'); return b

def short(text,limit=30):
    text=str(text)
    return text if len(text)<=limit else text[:limit-1].rstrip()+'…'

def dropdown(items):
    w=Gtk.ComboBoxText()
    for item in items: w.append_text(item)
    if items: w.set_active(0)
    return w

def set_cover(image,path):
    try:
        pixbuf=GdkPixbuf.Pixbuf.new_from_file_at_scale(path,96,96,True)
        image.set_from_pixbuf(pixbuf)
    except Exception: image.clear()

def load_palette_css(provider):
    palette=PALETTE.read_text(encoding='utf-8')
    style=CSS.read_text(encoding='utf-8')
    provider.load_from_data((palette+'\n'+style).encode())

class RiceKit(Gtk.Application):
    def __init__(self,mode,prewarm=False):
        super().__init__(application_id='org.ricekit.'+mode,flags=0); self.mode=mode; self.prewarm=prewarm; self.busy=False; self.refresh_inflight=False; self.volume_source=0; self.seek_source=0; self.progress_dragging=False; self.seek_pending_until=0.0
    def do_activate(self):
        if getattr(self,'window',None): self.toggle_popup(); return
        self.window=Gtk.ApplicationWindow(application=self,title='RiceKit '+self.mode.title())
        self.window.get_style_context().add_class('ricekit')
        self.window.set_decorated(False); self.window.set_resizable(False); self.window.set_default_size(CFG['ui']['width'],-1); self.window.set_size_request(CFG['ui']['width'],-1)
        GtkLayerShell.init_for_window(self.window)
        GtkLayerShell.set_namespace(self.window,'ricekit-'+self.mode)
        GtkLayerShell.set_layer(self.window,GtkLayerShell.Layer.TOP)
        for edge,enabled in ((GtkLayerShell.Edge.TOP,True),(GtkLayerShell.Edge.RIGHT,True),(GtkLayerShell.Edge.LEFT,False),(GtkLayerShell.Edge.BOTTOM,False)):
            GtkLayerShell.set_anchor(self.window,edge,enabled)
        GtkLayerShell.set_margin(self.window,GtkLayerShell.Edge.TOP,35)
        GtkLayerShell.set_margin(self.window,GtkLayerShell.Edge.RIGHT,8)
        GtkLayerShell.set_exclusive_zone(self.window,-1)
        GtkLayerShell.set_keyboard_mode(self.window,GtkLayerShell.KeyboardMode.ON_DEMAND)
        self.provider=Gtk.CssProvider(); load_palette_css(self.provider)
        screen=Gdk.Screen.get_default(); Gtk.StyleContext.add_provider_for_screen(screen,self.provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.apply_palette_background()
        self.monitor=GioFileMonitor(PALETTE,self.provider,screen,self)
        outer=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8); outer.set_margin_top(0); outer.set_margin_bottom(6); outer.set_margin_start(6); outer.set_margin_end(6)
        top_edge=Gtk.Box(); top_edge.get_style_context().add_class('rk-frame-top'); top_edge.set_size_request(-1,1); add(outer,top_edge)
        body=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8)
        (self.audio if self.mode=='audio' else self.music)(body)
        add(outer,body); outer.set_size_request(CFG['ui']['width']-12,-1); self.window.add(outer)
        self.window.connect('key-press-event',self.key_pressed)
        self.window.show_all()
        _minimum,natural=outer.get_preferred_size()
        self.window.set_default_size(CFG['ui']['width'],natural.height); self.window.resize(CFG['ui']['width'],natural.height)
        self.transition_token=0
        if self.prewarm:
            self.window.hide()
        else:
            GtkLayerShell.set_margin(self.window,GtkLayerShell.Edge.TOP,20); self.window.present(); self.animate(True)
            GLib.timeout_add(80,self.refresh_once)
        poll_ms=CFG['ui'].get('audio_poll_ms',350) if self.mode=='audio' else CFG['ui']['poll_ms']
        GLib.timeout_add(poll_ms,self.refresh)
        if self.prewarm: self.refresh()
    def animate(self,opening):
        self.transition_token+=1; token=self.transition_token; started=time.monotonic()
        def frame():
            if token!=self.transition_token: return GLib.SOURCE_REMOVE
            progress=min(1.0,(time.monotonic()-started)/0.22)
            eased=1-(1-progress)**3
            if opening:
                GtkLayerShell.set_margin(self.window,GtkLayerShell.Edge.TOP,20+round(15*eased))
            else:
                GtkLayerShell.set_margin(self.window,GtkLayerShell.Edge.TOP,35-round(15*eased))
            if progress<1: return GLib.SOURCE_CONTINUE
            if not opening:
                self.window.hide()
            return GLib.SOURCE_REMOVE
        GLib.timeout_add(16,frame)
    def toggle_popup(self):
        if self.window.get_visible(): self.animate(False)
        else:
            GtkLayerShell.set_margin(self.window,GtkLayerShell.Edge.TOP,20); self.window.show_all(); self.window.present(); self.animate(True); self.refresh()
    def key_pressed(self,_window,event):
        if event.keyval==Gdk.KEY_Escape: self.animate(False); return True
        return False
    def apply_palette_background(self):
        try:
            match=re.search(r'@define-color theme_bg (#[0-9a-fA-F]{6});',PALETTE.read_text())
            color=Gdk.RGBA(); color.parse(match.group(1) if match else '#17131e')
            self.window.override_background_color(Gtk.StateFlags.NORMAL,color)
        except (OSError,AttributeError): pass
    def audio(self,box):
        c=card(); add(box,c); self.now=label('Audio devices','rk-title'); add(c,self.now)
        row=Gtk.Box(spacing=7); self.mute=Gtk.Button(label='Mute'); self.mute.connect('clicked',lambda *_:async_call('wpctl','set-mute','@DEFAULT_AUDIO_SINK@','toggle')); add(row,self.mute)
        self.auto=Gtk.Switch(); self.auto.connect('state-set',self.auto_change); add(row,label('Auto switch','rk-subtle')); add(row,self.auto); add(c,row)
        self.bt_label=label('Bluetooth · no connected audio device','rk-subtle'); add(c,self.bt_label)
        add(c,label('OUTPUT','rk-subtle')); self.out=dropdown(['Loading…']); self.out.connect('changed',self.pick_sink); add(c,self.out)
        self.volume=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,1.5,.01); self.volume.set_draw_value(False); self.volume.connect('value-changed',self.set_volume); add(c,self.volume)
        add(c,label('INPUT','rk-subtle')); self.input=dropdown(['Loading…']); self.input.connect('changed',self.pick_source); add(c,self.input)
        c=card(); self.app_card=c; self.app_card.set_no_show_all(True); self.app_card.hide(); add(box,c); add(c,label('APPLICATIONS','rk-title')); self.streambox=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=5); add(c,self.streambox)
        self.sinks=[]; self.sources=[]
    def auto_change(self,sw,_param):
        async_call(str(ROOT/'modules/audio/auto-switch.py'),'enable' if sw.get_active() else 'disable'); return False
    def pick_sink(self,*_):
        i=self.out.get_active()
        if not self.busy and 0<=i<len(self.sinks): async_call(str(ROOT/'modules/audio/auto-switch.py'),'select',self.sinks[i]['name'])
    def pick_source(self,*_):
        i=self.input.get_active()
        if not self.busy and 0<=i<len(self.sources): async_call('pactl','set-default-source',self.sources[i]['name'])
    def set_volume(self,*_):
        if self.busy: return
        if self.volume_source: GLib.source_remove(self.volume_source)
        self.volume_source=GLib.timeout_add(70,self.apply_volume)
    def apply_volume(self):
        self.volume_source=0; async_call('wpctl','set-volume','@DEFAULT_AUDIO_SINK@',f'{self.volume.get_value():.2f}'); return GLib.SOURCE_REMOVE
    def collect_audio(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            sinks_f=pool.submit(json_cmd,'pactl','-f','json','list','sinks')
            sources_f=pool.submit(json_cmd,'pactl','-f','json','list','sources')
            default_f=pool.submit(call,'pactl','get-default-sink')
            volume_f=pool.submit(call,'wpctl','get-volume','@DEFAULT_AUDIO_SINK@')
            devices_f=pool.submit(call,'bluetoothctl','devices','Connected')
            streams_f=pool.submit(json_cmd,'pactl','-f','json','list','sink-inputs')
            sinks,sources=sinks_f.result(),sources_f.result()
            ds,p=default_f.result(),volume_f.result()
            default=ds.stdout.strip() if ds else ''
            volume=.5; muted=False
            if p:
                m=re.search(r'Volume: ([0-9.]+)',p.stdout); volume=float(m.group(1)) if m else volume; muted='[MUTED]' in p.stdout
            GLib.idle_add(self.apply_audio_devices,(sinks,sources,default,volume,muted))
            devices,streams=devices_f.result(),streams_f.result()
        connected=[line[7:] for line in devices.stdout.splitlines() if line.startswith('Device ')] if devices and devices.returncode==0 else []
        GLib.idle_add(self.apply_audio, (sinks,sources,default,volume,muted,json_cmd_state().get('auto_switch',CFG['audio']['auto_switch']),connected,streams))
    def apply_audio_devices(self,data):
        sinks,sources,default,volume,muted=data; self.busy=True; self.sinks=sinks
        self.out.remove_all()
        for sink in sinks: self.out.append_text(short(sink.get('description',sink.get('name','Output'))))
        if not sinks: self.out.append_text('No audio service')
        self.out.set_active(next((i for i,sink in enumerate(sinks) if sink.get('name')==default),0))
        self.sources=[source for source in sources if not source.get('name','').endswith('.monitor')]; self.input.remove_all()
        for source in self.sources: self.input.append_text(short(source.get('description',source.get('name','Input'))))
        if not self.sources: self.input.append_text('No input found')
        self.volume.set_value(volume); self.mute.set_label('Unmute' if muted else 'Mute')
        name=next((sink.get('description',default) for sink in sinks if sink.get('name')==default),'Audio devices')
        self.now.set_text('Bluetooth output active' if ('bluez' in default.lower() or 'bluetooth' in default.lower()) else name)
        self.busy=False
        return GLib.SOURCE_REMOVE
    def apply_audio(self,data):
        self.refresh_inflight=False
        sinks,sources,default,volume,muted,auto,connected,streams=data
        self.apply_audio_devices((sinks,sources,default,volume,muted)); self.auto.set_active(auto)
        self.bt_label.set_text('Bluetooth · '+(', '.join(connected) if connected else 'no connected devices'))
        for child in self.streambox.get_children(): self.streambox.remove(child)
        for stream in streams:
            props=stream.get('properties') or {}; title=props.get('application.name') or props.get('media.name') or props.get('application.process.binary','App')
            line=Gtk.Box(spacing=7); add(line,label(title)); scale=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,1.5,.01); scale.set_draw_value(False); scale.set_hexpand(True)
            try: scale.set_value(float(stream.get('volume',{}).get('front-left',{}).get('value',32768))/65536)
            except (ValueError,AttributeError,TypeError): scale.set_value(.5)
            idx=stream.get('index'); scale.connect('value-changed',lambda w,i=idx:async_call('pactl','set-sink-input-volume',str(i),f'{w.get_value()*100:.0f}%')); add(line,scale,True); add(self.streambox,line)
        if streams: self.app_card.show_all()
        else: self.app_card.hide()
        return GLib.SOURCE_REMOVE
    def music(self,box):
        c=card(); add(box,c); row=Gtk.Box(spacing=11); add(c,row)
        self.cover=Gtk.Image(); self.cover.set_size_request(96,96); add(row,self.cover)
        info=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4); info.set_hexpand(True); add(row,info,True)
        self.title=label('Nothing playing','rk-title'); self.artist=label('Open any MPRIS player','rk-subtle'); self.album=label('','rk-subtle')
        for w in (self.title,self.artist,self.album): add(info,w)
        self.players=[]
        self.progress=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1); self.progress.set_draw_value(False); self.progress.connect('value-changed',self.seek); self.progress.connect('button-press-event',self.seek_press); self.progress.connect('button-release-event',self.seek_release); add(c,self.progress)
        time_row=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL); self.elapsed=label('0:00','rk-subtle'); self.total=label('0:00','rk-subtle'); time_row.pack_start(self.elapsed,False,False,0); time_row.pack_end(self.total,False,False,0); add(c,time_row)
        buttons=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=8); buttons.set_halign(Gtk.Align.CENTER); add(c,buttons)
        for title,cmd in [('‹‹','previous'),('Ⅱ / ▶','play-pause'),('››','next')]:
            b=Gtk.Button(label=title); b.connect('clicked',lambda _b,c=cmd:self.control(c)); add(buttons,b)
        self.musicinfo={}; self.art_uri=''; self.art_loading=set()
    def selected_player(self):
        return self.players[0] if self.players else None
    def control(self,cmd):
        player=self.selected_player()
        if player: async_call('playerctl','-p',player,cmd)
    def seek_press(self,*_):
        self.progress_dragging=True
        return False
    def seek_release(self,*_):
        self.progress_dragging=False
        self.queue_seek()
        return False
    def seek(self,*_):
        if self.busy: return
        self.update_music_time()
        if self.progress_dragging: return
        self.queue_seek()
    def queue_seek(self):
        if self.seek_source: GLib.source_remove(self.seek_source)
        self.seek_source=GLib.timeout_add(100,self.apply_seek)
    def apply_seek(self):
        self.seek_source=0; player=self.selected_player(); duration=self.musicinfo.get('mpris:length')
        if player and duration:
            seconds=max(0,min(1,self.progress.get_value()/100))*float(duration)/1e6
            self.seek_pending_until=time.monotonic()+1.5
            async_call('playerctl','-p',player,'position',str(seconds))
        return GLib.SOURCE_REMOVE
    @staticmethod
    def format_time(seconds):
        seconds=max(0,int(seconds))
        hours,rest=divmod(seconds,3600); minutes,seconds=divmod(rest,60)
        return f'{hours}:{minutes:02d}:{seconds:02d}' if hours else f'{minutes}:{seconds:02d}'
    def update_music_time(self,position=None):
        try: duration=float(self.musicinfo.get('mpris:length') or 0)/1e6
        except (TypeError,ValueError): duration=0
        if position is None: position=self.progress.get_value()*duration/100
        self.elapsed.set_text(self.format_time(position)); self.total.set_text(self.format_time(duration))
    def collect_music(self):
        listed=call('playerctl','-l'); players=listed.stdout.splitlines() if listed and listed.returncode==0 else []
        preferred=re.compile('(?i)tauon')
        current=next((name for name in players if preferred.search(name)),None)
        data={'players':[current] if current else [],'current':current}
        if current:
            def meta(key):
                p=call('playerctl','-p',current,'metadata','--format','{{'+key+'}}'); return p.stdout.strip() if p else ''
            data.update(title=meta('xesam:title'),artist=meta('xesam:artist'),album=meta('xesam:album'),art=meta('mpris:artUrl'),duration=meta('mpris:length'))
            p=call('playerctl','-p',current,'position'); data['position']=p.stdout.strip() if p else ''
        GLib.idle_add(self.apply_music,data)
    def apply_music(self,data):
        self.refresh_inflight=False
        if not self.window.get_visible(): return GLib.SOURCE_REMOVE
        players=data['players']; current=data['current']
        self.players=players
        if not players:
            self.title.set_text('Nothing playing'); self.artist.set_text('Waiting for MPRIS player'); self.album.set_text(''); self.musicinfo={}; self.progress.set_value(0); self.update_music_time(0); return GLib.SOURCE_REMOVE
        self.title.set_text(data.get('title') or 'Unknown title'); self.artist.set_text(data.get('artist') or 'Unknown artist'); self.album.set_text(data.get('album') or '')
        art=data.get('art',''); uri=urllib.parse.urlparse(art)
        if art!=self.art_uri:
            self.art_uri=art
            if uri.scheme=='file' and Path(urllib.parse.unquote(uri.path)).is_file(): set_cover(self.cover,urllib.parse.unquote(uri.path))
            elif uri.scheme in ('http','https') and art not in self.art_loading:
                self.art_loading.add(art); threading.Thread(target=self.fetch_cover,args=(art,),daemon=True).start()
            else: self.cover.clear()
        self.musicinfo={'mpris:length':data.get('duration','')}
        if not self.progress_dragging and not self.seek_source and time.monotonic()>=self.seek_pending_until:
            duration=self.musicinfo['mpris:length']; position=data.get('position',''); self.busy=True
            try:
                position_seconds=float(position); duration_seconds=float(duration)/1e6
                self.progress.set_value(position_seconds/duration_seconds*100 if duration_seconds>0 else 0)
                self.update_music_time(position_seconds)
            except (ValueError,ZeroDivisionError): self.progress.set_value(0)
            self.busy=False
        else:
            self.update_music_time()
        return GLib.SOURCE_REMOVE
    def fetch_cover(self,uri):
        try:
            cache=Path(os.environ.get('XDG_CACHE_HOME',str(Path.home()/'.cache')))/'ricekit/covers'; cache.mkdir(parents=True,exist_ok=True)
            target=cache/(hashlib.sha256(uri.encode()).hexdigest()+'.img')
            if not target.exists():
                request=urllib.request.Request(uri,headers={'User-Agent':'RiceKit/1.0'})
                with urllib.request.urlopen(request,timeout=4) as response: payload=response.read(8*1024*1024+1)
                if len(payload)>8*1024*1024: raise ValueError('cover too large')
                temp=target.with_suffix('.tmp'); temp.write_bytes(payload); os.replace(temp,target)
            GLib.idle_add(self.apply_cover,uri,str(target))
        except Exception: pass
        finally: self.art_loading.discard(uri)
    def apply_cover(self,uri,path):
        if self.art_uri==uri and self.window.get_visible(): set_cover(self.cover,path)
        return GLib.SOURCE_REMOVE
    def refresh_once(self):
        self.refresh(); return GLib.SOURCE_REMOVE
    def refresh(self):
        if not self.window.get_visible() and self.mode!='audio': return GLib.SOURCE_CONTINUE
        if self.refresh_inflight: return GLib.SOURCE_CONTINUE
        self.refresh_inflight=True
        if self.mode=='audio':
            threading.Thread(target=self.collect_audio,daemon=True).start()
        else:
            threading.Thread(target=self.collect_music,daemon=True).start()
        return GLib.SOURCE_CONTINUE

class GioFileMonitor:
    def __init__(self,path,provider,screen,app):
        try:
            from gi.repository import Gio
            self.file=Gio.File.new_for_path(str(path)); self.monitor=self.file.monitor_file(Gio.FileMonitorFlags.NONE,None)
            self.monitor.connect('changed',lambda *_:GLib.idle_add(self.reload,provider,screen,app))
        except Exception: self.monitor=None
    @staticmethod
    def reload(provider,screen,app):
        try:
            load_palette_css(provider); Gtk.StyleContext.add_provider_for_screen(screen,provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION); app.apply_palette_background()
        except Exception: pass
        return GLib.SOURCE_REMOVE

def json_cmd_state():
    path=Path(os.environ.get('XDG_STATE_HOME',str(Path.home()/'.local/state')))/'ricekit/audio.json'
    try: return json.loads(path.read_text())
    except (OSError,ValueError): return {}

if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'audio'
    if mode not in ('audio','music'): raise SystemExit('usage: RiceKit.py [audio|music]')
    prewarm='--prewarm' in sys.argv[2:]
    raise SystemExit(RiceKit(mode,prewarm=prewarm).run([sys.argv[0]]))
