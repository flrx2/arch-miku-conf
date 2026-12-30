#!/usr/bin/env python3
"""Event driven Bluetooth ↔ wired default sink switching via PulseAudio protocol."""
from __future__ import annotations
import json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / 'config/config.json').read_text())['audio']
STATE = Path(os.environ.get('XDG_STATE_HOME', str(Path.home()/'.local/state'))) / 'ricekit/audio.json'

def run(*args, timeout=4):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None

def state():
    try: return json.loads(STATE.read_text())
    except (OSError, ValueError): return {}

def save(data):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    temp = STATE.with_suffix('.tmp')
    temp.write_text(json.dumps(data, indent=2) + '\n')
    os.replace(temp, STATE)

def sinks():
    p = run('pactl', '-f', 'json', 'list', 'sinks')
    if not p or p.returncode: return []
    try: return json.loads(p.stdout)
    except ValueError: return []

def is_bt(s):
    props = s.get('properties') or {}
    if props.get('api.bluez5.address') or props.get('device.bus') == 'bluetooth':
        return True
    # A known non-Bluetooth bus wins over model words like 'wireless' or 'headset'.
    if props.get('device.bus'):
        return False
    return bool(re.search(CONFIG['bluetooth_match'], str(s.get('description',''))+' '+s.get('name','')))

def ready(s):
    # A sink only appears after WirePlumber has created its audio node/profile.
    return s.get('state') in CONFIG['profile_ready_states'] and s.get('name')

def choose(items, pattern):
    rx = re.compile(pattern)
    return next((s for s in items if ready(s) and rx.search(s.get('description','')+' '+s.get('name',''))), None)

def switch(target):
    if not target: return False
    current = run('pactl','get-default-sink')
    if current and current.stdout.strip() == target['name']: return False
    result = run('pactl','set-default-sink',target['name'])
    if result and result.returncode == 0:
        # Move currently playing streams as well as future streams.
        listed = run('pactl','-f','json','list','sink-inputs')
        if listed and listed.returncode == 0:
            try:
                for stream in json.loads(listed.stdout): run('pactl','move-sink-input',str(stream['index']),target['name'])
            except (ValueError, KeyError, TypeError): pass
        return True
    return False

def select_sink(name):
    target = next((sink for sink in sinks() if sink.get('name') == name), None)
    if not target:
        return False
    current = run('pactl','get-default-sink')
    changed = switch(target)
    st = state(); st['auto_switch'] = False; st.pop('last_switch_monotonic', None); save(st)
    return changed or bool(current and current.stdout.strip() == name)

def evaluate():
    st = state()
    if not st.get('auto_switch', CONFIG['auto_switch']): return
    available = sinks()
    bt = next((s for s in available if is_bt(s) and ready(s)), None)
    # Do not call a USB wireless-dongle headset 'wired speakers' just because its
    # PipeWire node name begins with alsa_output. Prefer the motherboard line-out.
    wired = choose([s for s in available if not is_bt(s) and (s.get('properties') or {}).get('device.bus') != 'usb'], CONFIG['wired_match'])
    target = bt or wired
    if not target: return
    now = time.monotonic()
    if now - float(st.get('last_switch_monotonic', 0)) < CONFIG['switch_cooldown_seconds']: return
    if switch(target):
        st['last_switch_monotonic'] = now
        st['last_switch'] = target['name']
        save(st)

def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'enable':
        st = state(); st['auto_switch'] = True; st.pop('last_switch_monotonic', None); save(st); evaluate(); return 0
    if len(sys.argv) > 1 and sys.argv[1] == 'disable':
        st = state(); st['auto_switch'] = False; save(st); return 0
    if len(sys.argv) > 2 and sys.argv[1] == 'select':
        return 0 if select_sink(sys.argv[2]) else 1
    # pactl subscribe emits sink/server events. Reconnect with bounded backoff if
    # the PulseAudio compatibility socket restarts; no perpetual polling loop.
    delay = 1
    while True:
        proc = None
        try:
            proc = subprocess.Popen(['pactl','subscribe'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
            delay = 1
            # Reconcile existing devices immediately; the event stream only covers changes after subscription.
            evaluate()
            for line in proc.stdout:
                if 'sink' in line or 'server' in line:
                    evaluate()
            proc.wait()
        except (OSError, BrokenPipeError): pass
        finally:
            if proc and proc.poll() is None: proc.terminate()
        time.sleep(delay)
        delay = min(30, delay*2)

if __name__ == '__main__': raise SystemExit(main())
