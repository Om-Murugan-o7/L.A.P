import smart,sequence,actions,extras,tempfile
from unittest.mock import patch,Mock
from pathlib import Path
with tempfile.TemporaryDirectory() as d,patch.object(smart,'DB',Path(d)/'test.db'):
    def run(q):return sequence.run(q,lambda text:text)
    assert 'Learned' in run('teach works best seven means workspace seven')
    assert run('works best seven')=='workspace 7'
    assert 'removed' in run('forget phrase works best seven')
    assert 'Try' in run('teach hello means reboot')
    assert 'set' in run('remind me in ten minutes to stretch')
    assert 'stretch' in run('list reminders')
    assert 'cancelled' in run('cancel reminder one')
    run('remind me in one minute to stretch')
    run('battery alert at 30 percent')
    with patch.object(smart,'notify') as alert,patch.object(smart,'reading',return_value=(28,'Discharging',14000000,7000000,70000)),patch.object(smart.time,'time',return_value=smart.time.time()+80):
        smart.tick();smart.tick()
        assert alert.call_count==2
        assert '30 minutes' in run('battery advice')
    assert 'No reminders' in run('list reminders')
    with patch.object(actions,'query',return_value={'address':'0xab'}),patch.object(extras,'mapped',return_value=[dict(workspace={'id':7},address='0xab',**{'class':'google-chrome'})]),patch.object(extras,'dispatch') as focus,patch.object(actions,'desktop',return_value='Opening chrome') as launch:
        assert 'Focused' in run('Chrome seven')
        focus.assert_called_once()
        launch.assert_not_called()
        run('Chrome two')
        run('open another chrome seven')
        assert launch.call_count==2
print('All smart features passed')
