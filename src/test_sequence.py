from launch_fixture import successful_windows
from unittest.mock import patch,Mock
import sequence,actions
answer=Mock(return_value='OK.')
ask=Mock(return_value='seven')
with patch.object(actions,'query',side_effect=lambda k: {'id':1} if k=='activeworkspace' else []),patch.object(actions,'workspace',return_value=None) as ws,successful_windows() as launch:
    r=sequence.run('Chrome and sound forty then battery',answer,ask)
    print(r)
    ask.assert_called_once_with('Which workspace?')
    ws.assert_called_with(7)
    assert [x.args[0] for x in answer.call_args_list]==['volume forty','battery']
    launch.reset_mock()
    for q in ['chrome and reboot','chrome then volume 500','chrome and spotify']:
        print(sequence.run(q,answer,lambda _:'cancel'))
        launch.assert_not_called()
    sequence.run('Chrome three and Spotify four',answer,ask)
    assert launch.call_count==2
print('Compound tests passed')
