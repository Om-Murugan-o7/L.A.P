from launch_fixture import successful_windows
import actions as a,simple
from unittest.mock import Mock,patch
with patch.object(a,'query',return_value=[]),patch.object(a,'workspace',return_value=None) as ws,successful_windows() as launch:
    for name in a.APPS:
        ask=Mock(return_value='seven')
        result=simple.run(name,None,ask)
        ask.assert_called_once_with('Which workspace?')
        assert result.startswith('Opened'),(name,result)
        ws.assert_called_with(7)
    for phrase in ['Chrome seven','open chrome on workspace seven','chrome in desktop 7','Chrome 7']:
        ask=Mock()
        assert 'workspace 7' in simple.run(phrase,None,ask)
        ask.assert_not_called()
    for word in ('cancel','-1','100','zero',None):
        launch.reset_mock()
        assert simple.run('chrome',None,lambda _:word)=='Cancelled.'
        launch.assert_not_called()
print(len(a.APPS),'apps and workspace prompts passed')
