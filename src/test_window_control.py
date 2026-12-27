import actions,sequence,extras,smart
from unittest.mock import patch,Mock
w=dict(address='0xabc',pid=9,workspace=dict(name='4',id=4),mapped=True,**{'class':'google-chrome'})
hidden=dict(w,workspace=dict(name='special:appbubble-0xabc'))
def run(q,reply='cancel'):
    return sequence.run(q,actions.handle,lambda _:reply)
with patch.object(extras,'dispatch') as dispatch,patch.object(actions,'query',return_value=[w]):
    ask=Mock(side_effect=AssertionError)
    assert 'Requested close' in sequence.run('close Chrome',actions.handle,ask)
    ask.assert_not_called()
    dispatch.assert_called_once()
    assert 'address:0xabc' in dispatch.call_args.args[0]
with patch.object(extras,'dispatch') as dispatch,patch.object(actions,'query',side_effect=[w,[dict(w,pid=10)]]):
    assert 'Window changed' in run('close this window')
    dispatch.assert_not_called()
with patch.object(extras,'dispatch') as dispatch,patch.object(actions,'query',return_value=[w,w]):
    assert 'Several' in run('close Chrome')
    dispatch.assert_not_called()
with patch.object(extras,'spawn') as spawn,patch.object(actions,'query',side_effect=[[w],[hidden],[hidden],[w]]):
    assert 'Minimized' in run('minimise chrome on workspace four')
    assert 'Restored' in run('restore Chrome')
    assert [c.args[0][1] for c in spawn.call_args_list]==['--minimize-window','--restore-window']
print('Window control simulations passed')
