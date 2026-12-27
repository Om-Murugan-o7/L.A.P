import wake
from unittest.mock import patch,MagicMock
mic=MagicMock()
mic.__enter__.return_value.stdout.read.side_effect=[bytes(4096),b'']
d=MagicMock()
d.empty.return_value=False
d.front.samples=[0.1]*8000
with patch.object(wake.app,'stream',return_value=mic),patch.object(wake.voice,'vad',return_value=d),patch.object(wake,'phrase',side_effect=[False,True]),patch.object(wake.voice,'verified') as check,patch.object(wake,'diagnostic'),patch.object(wake,'notice') as notice:
    wake.wait([],None)
    check.assert_not_called()
    notice.assert_not_called()
for ok in [False,True]:
    with patch('wake_chime.play') as alert,patch.object(wake,'unlocked',return_value=True),patch.object(wake.voice,'capture',side_effect=['first','second']),patch.object(wake.voice,'verified',side_effect=[False,ok]),patch.object(wake.voice,'transcribe',return_value='test') as stt,patch.object(wake,'notice'),patch.object(wake.app,'bubble'),patch.object(wake.app,'hud'),patch.object(wake.app,'speak'),patch.object(wake.sequence,'run') as run:
        wake.turn([],None,None)
        assert alert.call_count==2-int(ok)
        if ok:stt.assert_called_once_with('second')
        else:stt.assert_not_called()
        assert run.call_count==int(ok)
print('Wake and command verification passed')
