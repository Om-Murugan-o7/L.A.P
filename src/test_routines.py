from launch_fixture import successful_windows
from unittest.mock import Mock,patch
from pathlib import Path
import tempfile,routines,sequence,actions
with tempfile.TemporaryDirectory() as d,patch.object(routines,'PATH',Path(d)/'test.json'),successful_windows() as launch,patch.object(actions,'query',side_effect=lambda k: {'id':1} if k=='activeworkspace' else []),patch.object(actions,'workspace',return_value=None) as ws:
    for name,parts in routines.load().items():assert sequence.plan(parts),name
    answer=Mock(return_value='OK.')
    assert 'Saved' in sequence.run('save routine class as chrome two and notes three',answer)
    launch.assert_not_called()
    print(sequence.run('class routine',answer))
    assert launch.call_count==2
    assert 'supported' in sequence.run('save routine bad as terminal and reboot',answer)
    assert 'bad' not in routines.load()
    print(sequence.run('good morning',answer))
print('Routine tests passed')
