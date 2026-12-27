from launch_fixture import successful_windows
from unittest.mock import patch
import actions as a,extras,catalog,assistant,controls
with patch.object(a,'query',return_value={'id':1}),successful_windows() as launch,patch.object(a,'workspace',return_value=None) as ws:
    for name,cmd in a.APPS.items():
        launch.reset_mock()
        result=a.handle('open '+name)
        assert launch.called and launch.call_args.args[0]==cmd,(name,result)
    for q in ['open spotify on workspace four','open Android Studio in workspace 4','open OBS in workspace four']:
        assert 'Opened' in a.handle(q)
        ws.assert_called_with(4)
    for q in ['open chrome; reboot','open spotify in workspace zero','open unsupported app','open files in workspace 500']:
        launch.reset_mock()
        assert a.handle(q)
        launch.assert_not_called()
    for name,cmd in extras.TOOLS.items():
        a.handle(name)
        assert launch.call_args.args[0]==cmd
    a.handle('search github for paper & pencils')
    assert launch.call_args.args[0][-1].endswith('paper+%26+pencils')
with patch.object(a,'query',return_value={'address':'0x123'}),patch.object(a,'run',return_value='ok') as run:
    a.handle('send this window to workspace eight')
    assert 'workspace=8,follow=false' in run.call_args.args[-1]
    a.handle('focus left')
    assert 'direction="left"' in run.call_args.args[-1]
with patch.object(controls,'get',return_value=.4),patch.object(controls,'set_value') as setval:
    a.handle('increase volume by ten percent')
    setval.assert_called_with('volume',.5)
assert 'Win+S' in a.handle('shortcut for minimize')
print('All indexed launches, aliases, app targeting, shortcut, search, volume and window simulations passed.')
