import actions as a,smart,extras
from unittest.mock import patch
def window(space=4,app='google-chrome'):
    return dict(address='0x7',workspace={'id':space},mapped=True,**{'class':app})
with patch.object(a.time,'sleep'),patch.object(a.subprocess,'Popen') as launch,patch.object(a,'query') as query:
    launch.return_value.pid=123
    launch.return_value.poll.return_value=1
    query.return_value=[]
    assert a.launch_window('chrome',['gtk-launch'],4).startswith('Could not complete')
    launch.return_value.poll.return_value=0
    for before,after in [([],[]),([],[window(3)]),([window()],[window()]),([],[window(app='kitty')])]:
        query.side_effect=[before]+[after]*6
        assert a.launch_window('chrome',['gtk-launch'],4).startswith('I could not verify')
    query.side_effect=[[],[],[window()]]
    assert a.launch_window('chrome',['gtk-launch'],4)=='Opened chrome on workspace 4.'
    with patch.object(extras,'mapped',return_value=[window()]),patch.object(extras,'dispatch'):
        query.side_effect=[{'address':'0x9'}]*3
        assert smart.reuse('chrome','4').startswith('I could not verify')
print('Display and launch checks passed')
