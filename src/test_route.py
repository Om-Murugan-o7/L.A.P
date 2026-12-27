from unittest.mock import patch
import mic_route as m
bt=dict(name='bluez_input.buds',index=1)
usb=dict(name='alsa_input.usb-microphone',index=2)
internal=dict(name='alsa_input.pci-sound',index=3,active_port='analog-input-internal-mic')
monitor=dict(name='alsa_output.usb-speaker.monitor',index=4)
assert m.choose([internal,usb,bt])==bt
assert m.choose([internal,usb])==usb
assert m.choose([monitor,internal])==internal
assert m.choose([monitor]) is None
for devices,old,expected in [([internal,bt],3,bt),([internal],1,internal),([internal,usb],1,usb)]:
    streams=[dict(index=i,source=old,properties={'node.name':tag}) for i,tag in enumerate(['other',m.TAG])]
    with patch.object(m,'listing',side_effect=[devices,streams]),patch.object(m.subprocess,'run') as move:
        m.route()
        move.assert_called_once_with(['pactl','move-source-output','1',expected['name']],timeout=2,check=True)
print('Mic routing passed')
buds=dict(name='bluez_output.buds',index=10)
headphones=dict(name='alsa_output.pci-audio',active_port='analog-output-headphones',index=11)
speakers=dict(name='alsa_output.pci-audio',active_port='analog-output-speaker',index=12)
usb_out=dict(name='alsa_output.usb-dac',index=13)
hdmi=dict(name='alsa_output.pci-hdmi',index=14)
for devices,expected in [([speakers,usb_out,buds],buds),([speakers,usb_out],usb_out),([headphones,hdmi],headphones),([hdmi,speakers],speakers)]:
    with patch.object(m,'listing',return_value=devices):
        assert m.playback()[0][-1]==expected['name']
    streams=[dict(index=i,sink=99,properties={'node.name':tag}) for i,tag in enumerate(['other',m.PLAYBACK])]
    with patch.object(m,'listing',side_effect=[devices,streams]),patch.object(m.subprocess,'run') as move:
        m.route(True)
        move.assert_called_once_with(['pactl','move-sink-input','1',expected['name']],timeout=2,check=True)
print('Output routing passed')
