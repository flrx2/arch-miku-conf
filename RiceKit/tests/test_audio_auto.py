import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'modules/audio/auto-switch.py'
spec = importlib.util.spec_from_file_location('ricekit_audio_auto', SCRIPT)
auto = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auto)

class Proc:
    def __init__(self, out='', code=0): self.stdout, self.returncode = out, code

class AudioAutoTests(unittest.TestCase):
    def test_usb_wireless_headset_is_not_bluetooth(self):
        sink={'name':'alsa_output.usb-headset','description':'Wireless Gaming Headset','properties':{'device.bus':'usb'}}
        self.assertFalse(auto.is_bt(sink))

    def test_bluez_address_marks_sink_as_bluetooth(self):
        sink={'name':'alsa_output.custom','description':'Quiet Earphones','properties':{'api.bluez5.address':'00:11'}}
        self.assertTrue(auto.is_bt(sink))

    def test_usb_headset_does_not_steal_auto_route(self):
        usb={'name':'alsa_output.usb-headset','description':'Wireless Gaming Headset','state':'RUNNING','properties':{'device.bus':'usb'}}
        speakers={'name':'alsa_output.pci-speakers','description':'Built-in Analog Stereo','state':'IDLE','properties':{'device.bus':'pci'}}
        with tempfile.TemporaryDirectory() as tmp:
            old=auto.STATE; auto.STATE=Path(tmp)/'state.json'; auto.save({'auto_switch':True})
            with patch.object(auto,'sinks',return_value=[usb,speakers]), patch.object(auto,'switch',return_value=True) as switch, patch.object(auto.time,'monotonic',return_value=100):
                auto.evaluate(); switch.assert_called_once_with(speakers)
            auto.STATE=old

    def test_manual_select_moves_stream_and_disables_auto(self):
        sink={'name':'speakers','description':'Speakers','state':'IDLE'}
        responses=[Proc('headset\n'),Proc('headset\n'),Proc('',0),Proc('[{"index":17}]'),Proc('',0)]
        with tempfile.TemporaryDirectory() as tmp:
            old=auto.STATE; auto.STATE=Path(tmp)/'state.json'; auto.save({'auto_switch':True})
            with patch.object(auto,'sinks',return_value=[sink]), patch.object(auto,'run',side_effect=responses) as run:
                self.assertTrue(auto.select_sink('speakers'))
                self.assertIn(('pactl','move-sink-input','17','speakers'),[c.args for c in run.call_args_list])
                self.assertFalse(auto.state()['auto_switch'])
            auto.STATE=old

    def test_bluetooth_sink_waits_for_ready_state(self):
        waiting={'name':'bluez_output.test','description':'Wireless Headphones','state':'UNLINKED','properties':{'api.bluez5.address':'00:11'}}
        ready=dict(waiting,state='IDLE')
        self.assertTrue(auto.is_bt(waiting))
        self.assertFalse(auto.ready(waiting))
        self.assertTrue(auto.ready(ready))

    def test_manual_mode_does_not_switch(self):
        with tempfile.TemporaryDirectory() as tmp:
            old=auto.STATE; auto.STATE=Path(tmp)/'state.json'
            auto.save({'auto_switch':False})
            with patch.object(auto,'sinks') as sinks, patch.object(auto,'switch') as switch:
                auto.evaluate()
                sinks.assert_not_called(); switch.assert_not_called()
            auto.STATE=old

    def test_switch_skips_existing_default(self):
        sink={'name':'alsa_output.pci','description':'Speakers','state':'RUNNING'}
        with patch.object(auto,'run',return_value=Proc('alsa_output.pci\n')) as run:
            self.assertFalse(auto.switch(sink))
            run.assert_called_once_with('pactl','get-default-sink')

    def test_auto_prefers_ready_bluetooth_and_does_not_repeat(self):
        bt={'name':'bluez_output.test','description':'Wireless Headphones','state':'IDLE','properties':{'api.bluez5.address':'00:11'}}
        speaker={'name':'alsa_output.pci','description':'Analog Stereo Speakers','state':'RUNNING'}
        with tempfile.TemporaryDirectory() as tmp:
            old=auto.STATE; auto.STATE=Path(tmp)/'state.json'
            with patch.object(auto,'sinks',return_value=[speaker,bt]), patch.object(auto,'switch',return_value=True) as switch, patch.object(auto.time,'monotonic',return_value=100):
                auto.evaluate()
                switch.assert_called_once_with(bt)
                switch.reset_mock()
                auto.evaluate()
                switch.assert_not_called()
            auto.STATE=old

if __name__=='__main__': unittest.main()
