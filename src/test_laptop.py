from unittest.mock import patch
import actions as a,extras,sequence,simple,laptop,assistant
def local(q):
    result=sequence.run(q,a.handle)
    assert result and not result.startswith(('Unsupported','I missed','Could not complete')), (q,result)
    return result
with patch.object(extras,'spawn') as spawn:
    for phrase in list(laptop.MENUS)+['take a screenshot','open clipboard','open theme picker','choose wallpaper','pick colour']:
        spawn.reset_mock()
        local(phrase)
        assert spawn.call_count==1,phrase
with patch.object(extras,'dispatch') as fire,patch.object(a,'query',return_value={'address':'0x14','floating':True}):
    for phrase in ['maximize','go full screen','exit fullscreen','make this window wider','narrower','window taller','shorter','pin this window']:
        fire.reset_mock()
        local(phrase)
        assert fire.call_count==1,phrase
with patch.object(a,'run',return_value='1') as run:
    local('turn on keyboard light')
    assert run.call_args_list[0].args[-1]=='2'
    run.reset_mock()
    local('keyboard backlight low')
    assert run.call_args_list[0].args[-1]=='1'
    run.reset_mock()
    assert sequence.run('keyboard light off and reboot',a.handle).startswith('I missed')
    run.assert_not_called()
with patch.object(assistant,'chat',side_effect=AssertionError),patch.object(assistant.online,'answer',side_effect=AssertionError):
    for phrase in sorted(laptop.INFO):
        local(phrase)
    assert 'GiB' in local('battery health and disk space')
    assert 'Workspace' in local('all workspaces')
assert simple.simplify('sound up by ten')=='raise volume by ten'
assert simple.simplify('set the screen brightness to twenty-five percent')=='brightness twenty five percent'
print('Laptop controls, menus, reports, phrases and compound validation passed')

for spoken,command in {
 'Please tell me the current battery level':'battery',
 'Can you tell me the time':'time',
 'What is my system status':'system status',
 'Check my current brightness':'current brightness',
 'Play next song':'next track',
 'Turn down my brightness':'lower brightness',
 'Increase my volume by ten percent':'raise volume by ten percent',
 'Please tell me the current workspace':'current workspace',
}.items():
    assert simple.simplify(spoken)==command,(spoken,simple.simplify(spoken))
print('Natural language command tests passed')
