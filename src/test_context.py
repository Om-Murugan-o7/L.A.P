from unittest.mock import Mock,patch
import context8 as c,simple
c.opened('chrome')
assert c.follow('where is it')=='where is chrome'
spy=Mock(return_value='Earth is a planet.')
c.converse('What is Earth?',spy,None)
c.converse('Tell me more',spy,None)
assert 'Earth' in spy.call_args.args[1]
with patch('context8.time.monotonic',return_value=c.expires+1):
 assert c.follow('where is it')=='missing app context'
 assert not c.history
print('Context tests passed')
