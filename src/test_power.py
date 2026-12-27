import power10 as p
from unittest.mock import patch
import tempfile
from pathlib import Path
assert p.policy(False,25,60000,'performance').ms==0
assert p.policy(True,80,88000,'performance').threads==2
assert p.policy(False,70,60000,'performance').threads==2
assert p.policy(True,75,66000,'performance').threads==4
with tempfile.TemporaryDirectory() as tmp,patch.object(p,'state',Path(tmp)/'test'):
    assert 'saver' in p.handle('save battery')
    assert 'auto' in p.handle('automatic power')
print('Power tests passed')
