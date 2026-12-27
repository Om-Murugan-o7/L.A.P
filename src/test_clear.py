import actions,extras,sequence
from unittest.mock import patch,Mock
def w(n,name,space):
    return dict(address=hex(n),pid=n,mapped=True,workspace={'id':space},**{'class':name})
clients=[w(1,'Chrome',3),w(2,'Chrome',3),w(3,'Kitty',3),w(4,'Spotify',2),w(5,'hidden',-3)]
def query(k):return {'id':3} if k=='activeworkspace' else clients
with patch('window_control.select_apps',return_value=set()) as picker,patch.object(actions,'query',side_effect=query),patch.object(extras,'dispatch') as close,patch.object(extras,'spawn') as spawn:
    ask=Mock()
    sequence.run('clear workspace',actions.handle,ask)
    picker.assert_called_once_with(3,{'Chrome':2,'Kitty':1})
    close.assert_not_called()
    picker.side_effect=lambda space,counts:clients.pop(2) and set(counts)
    sequence.run('clear this workspace',actions.handle,ask)
    close.assert_not_called()
    picker.side_effect=None
    picker.return_value={'Chrome'}
    sequence.run('clear workspace',actions.handle,ask)
    picker.assert_called_with(3,{'Chrome':2})
    assert close.call_count==2
    sequence.run('clear workspace two',actions.handle,ask)
    picker.assert_called_with(2,{'Spotify':1})
    ask.assert_not_called()
    sequence.run('minimise workspace',actions.handle)
    spawn.assert_called_once_with([extras.BUBBLE,'--minimize-workspace','3'])
    assert close.call_count==2
print('Preview, cancellation, changed list, close and minimize scope passed')
clients=[w(6,'Chrome',7),w(7,'Kitty',7),w(8,'Chrome',3)]
with patch.object(actions,'query',side_effect=query),patch.object(extras,'dispatch') as close,patch('window_control.select_apps',return_value={'Kitty'}) as picker:
    for q in ['clear workspace seven','clear workspace 7','clear workspace number seven','clear workspace7']:
        ask=Mock()
        sequence.run(q,actions.handle,ask)
        ask.assert_not_called()
        close.assert_called_once_with('hl.dsp.window.close({window="address:0x7"})')
        close.reset_mock()
    picker.return_value=set()
    sequence.run('clear workspace 7',actions.handle,ask)
    sequence.run('clear workspace 0',actions.handle,ask)
    close.assert_not_called()
print('Numbered workspace selection passed')
import window_control
with patch('subprocess.run') as ui:
    apps={'Chrome':2,'Kitty':1}
    for output,expected in [('{"keep":["Chrome"]}',{'Kitty'}),('{"keep":[]}',set(apps)),('',set()),('{"keep":["Chrome","Kitty"]}',set()),('[]',None)]:
        ui.return_value.stdout=output
        assert window_control.select_apps(7,apps)==expected
print('Keep list, cancellation and invalid output passed')
