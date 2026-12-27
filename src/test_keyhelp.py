import sequence,catalog,simple,keyhelp
from unittest.mock import patch,Mock
answer=Mock(side_effect=AssertionError)
with patch.object(catalog,'binds',return_value=[('Win+D','[Custom] Screenshot'),('Win+7','[Workspaces] navigate to workspace 7'),('Win+L','[Custom] lock session')]):
    for q in ['keybind for screenshot','screen shot key','how do I take a screenshot?','what does windows plus d do','what is the shortcut to take a screenshot','key binding for screenshot']:
        assert sequence.run(q,answer)=='Win+D for Screenshot',q
    assert sequence.run('workspace seven shortcut',answer).startswith('Win+7 ')
    assert sequence.run('lock key',answer).startswith('Win+L ')
    assert sequence.run('shortcut for missing',answer).startswith('No matching')
for q in ['control wheel','screenshot','shutdown','lock','workspace seven','chrome','brightness up']:
    assert keyhelp.question(q) is None,q
assert simple.simplify('screenshot')=='region screenshot'
assert simple.simplify('keys')=='open shortcut menu'
print('Shortcut questions passed')
