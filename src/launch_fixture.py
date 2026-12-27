"""Simulate a new visible window appearing after each successful launch."""
from contextlib import contextmanager
from unittest.mock import patch
import actions

@contextmanager
def successful_windows():
    def snapshots():
        while True:
            yield {}
            yield {'0x1':{'pid':4242}}
    with patch.object(actions,'visible',side_effect=snapshots()),patch.object(actions.time,'sleep'),patch.object(actions.subprocess,'Popen') as launch:
        launch.return_value.pid=4242
        launch.return_value.poll.return_value=None
        yield launch
