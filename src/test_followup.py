from unittest.mock import patch
import wake
for q in ['thanks','Thank you, LAP!','sorry','okay','stop','OK','bye','all done','never mind',"That's all."]:
    assert wake.closing(q),q
for q in ['okay, open Chrome','stop music','thank you for helping','sorry repeat that']:
    assert not wake.closing(q),q
print('Closure tests passed')
with patch('wake_chime.finish') as finish,patch.object(wake,'unlocked',return_value=True),patch.object(wake.voice,'capture',return_value='short'),patch.object(wake,'local_close',return_value=True),patch.object(wake.voice,'verified',return_value=False),patch.object(wake.voice,'transcribe') as cloud,patch.object(wake,'notice') as notice,patch.object(wake,'diagnostic'),patch.object(wake.app,'hud'),patch.object(wake.sequence,'run') as run:
    assert wake.turn([],None,None) is None
    finish.assert_called_once_with()
    notice.assert_called_once_with('Standing by.',1400)
    cloud.assert_not_called()
    run.assert_not_called()
print('Local standby passed')
for text in [None,'thanks','battery','lock','shutdown','okay, restart','power down','power off','reboot','close chrome','clear my current workspace 4','clear workspace7']:
    sensitive=text not in (None,'thanks','battery','lock')
    for accepted in (False,True):
        with patch('wake_chime.play') as alert,patch('wake_chime.finish') as finish,patch.object(wake,'unlocked',return_value=True),patch.object(wake.voice,'capture',return_value=text) as capture,patch.object(wake.voice,'verified',return_value=accepted) as check,patch.object(wake.voice,'transcribe',return_value=text),patch.object(wake,'notice'),patch.object(wake.app,'bubble'),patch.object(wake.app,'hud'),patch.object(wake.app,'speak'),patch.object(wake.sequence,'run',return_value='reply') as run:
            result=wake.turn([],None,None,'last answer')
            assert finish.call_count==int(text=='thanks')
            if text is None:alert.assert_called_once_with(wake.wake_chime.TIMEOUT)
            elif sensitive and not accepted:alert.assert_called_once_with(wake.wake_chime.MISMATCH)
            else:alert.assert_not_called()
            assert capture.call_args.kwargs['start_timeout']==60
            assert check.called==sensitive,text
            assert run.called==(text not in (None,'thanks') and (accepted or not sensitive)),text
            assert result==('reply' if run.called else None)
for request,replies,matches,verb in [
    ('reboot',['Okay.'],[True],'reboot'),
    ('restart',['Yes, reboot my laptop.'],[False,True],'reboot'),
    ('reboot',[],[False,False],None),
    ('power down',['Yes, power down my laptop.'],[True],'poweroff'),
    ('power down',['no'],[True],None),
    ('power off',['Yes, power off my laptop.'],[True],'poweroff'),
    ('poweroff',['','confirm power off'],[True,True],'poweroff'),
    ('power off',['cancel'],[True],None),
    ('reboot',['no'],[True],None),
    ('reboot',['yes power off my laptop'],[True],None)]:
    with patch('wake_chime.play') as alert,patch.object(wake,'unlocked',return_value=True),patch.object(wake.voice,'capture',side_effect=['request']+['reply']*len(matches)),patch.object(wake.voice,'verified',side_effect=[True]+matches) as check,patch.object(wake.voice,'transcribe',side_effect=[request]+replies),patch.object(wake,'notice'),patch.object(wake.app,'bubble'),patch.object(wake.app,'hud'),patch.object(wake.app,'speak'),patch.object(wake.app.actions,'run') as dispatch:
        wake.turn([],None,None,'last answer')
        assert check.call_count==1+len(matches)
        assert alert.call_count==matches.count(False)+replies.count('')
        if verb:dispatch.assert_called_once_with('systemctl','--no-block',verb)
        else:dispatch.assert_not_called()
print('Trust timeout, sensitive commands and confirmations passed')
