from launch_fixture import successful_windows
import wake,voice,assistant as app,actions
from unittest.mock import patch,Mock
for response in ('seven','cancel','here'):
    with patch('wake_chime.start'),patch('wake_chime.play'),patch.object(wake,'unlocked',return_value=True),patch.object(voice,'capture',side_effect=['first','reply']),patch.object(voice,'verified',side_effect=[True]) as check,patch.object(voice,'transcribe',side_effect=['Chrome.',response]) as stt,patch.object(app,'speak') as speak,patch.object(app,'hud'),patch.object(actions,'query',side_effect=lambda k: {'id':1} if k=='activeworkspace' else []),patch.object(actions,'workspace',return_value=None) as ws,successful_windows() as launch,patch.object(wake.subprocess,'run'):
        wake.turn([],Mock(),None)
        assert speak.call_args_list[0].args==('Which workspace?',)
        if response=='seven':
            ws.assert_called_once_with(7)
            assert '--new-window' in launch.call_args.args[0]
        elif response=='here':
            ws.assert_not_called()
            launch.assert_called_once()
        else:
            ws.assert_not_called()
            launch.assert_not_called()
        assert stt.call_count==2 and check.call_count==1
print('Verified two-turn routing, cancellation, current workspace and trusted replies')
