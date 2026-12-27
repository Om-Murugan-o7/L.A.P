from unittest.mock import Mock,patch
import actions,controls,sequence,os
def request(text,reply=None,guard=lambda:True):
    return sequence.run(text,actions.handle,reply,guard)
with patch.dict(os.environ,XDG_SESSION_ID='42'),patch.object(actions,'run') as run,patch.object(controls,'run') as mixer:
    for q,action,verb in [('power down','shutdown','poweroff'),('powerdown','shutdown','poweroff'),('power off','shutdown','poweroff'),('poweroff','shutdown','poweroff'),('shut down my laptop','shutdown','poweroff'),('reboot','reboot','reboot')]:
        for reply in [None,'no','cancel','cancle','yes but wait','do not do it','confirm '+action+' later','confirm '+('shutdown' if action=='reboot' else 'reboot')]:
            assert request(q,lambda _:reply)=='Cancelled.'
        confirm=Mock(return_value='confirm '+action)
        assert request(q,confirm,Mock(side_effect=[True,False]))=='Cancelled.'
        run.assert_not_called()
        for reply in ['confirm '+action,'Yes!','okay','OK','do it','confirm']:
            request(q,lambda _:reply)
            run.assert_called_once_with('systemctl','--no-block',verb)
            run.reset_mock()
    ask=Mock(side_effect=AssertionError)
    request('lock screen',ask)
    run.assert_called_once_with('loginctl','lock-session','42')
    assert sequence.plan(['brightness 20','shutdown']) is None
    for name,state in [('Wi-Fi','on'),('Wi-Fi','off'),('Bluetooth','on'),('Bluetooth','off')]:
        run.reset_mock()
        wifi=name=='Wi-Fi'
        run.side_effect=['',('enabled' if state=='on' else 'disabled') if wifi else '\tPowered: '+('yes' if state=='on' else 'no')]
        cmd='turn '+state+' my '+name if state=='on' else name+' off'
        assert request(cmd)==f'{name} is {state}.',cmd
        assert run.call_args_list[0].args==(('nmcli','radio','wifi',state) if wifi else ('bluetoothctl','--timeout','3','power',state))
    run.side_effect=['','disabled']
    assert request('enable wifi').startswith('Could not complete')
    for phrase,value in [('sound off','1'),('turn on sound','0')]:
        request(phrase)
        mixer.assert_called_with('wpctl','set-mute',controls.sink,value)
    request('sound forty')
    mixer.assert_called_with('wpctl','set-volume',controls.sink,'0.4')
    mixer.return_value='1000'
    request('brightness 60%')
    mixer.assert_called_with('brightnessctl','-q','set','600')
print('Device simulation passed')
