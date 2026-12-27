import sequence
from unittest.mock import Mock
for question,expected in [('gestures','Four fingers'),('touchpad','Three fingers'),('what are my touchpad gestures','Three fingers'),('3 finger swipe left','next workspace'),('three fingers right','wrapping'),('3 finger down and hold','this workspace'),('three finger up','expand'),('four finger down','except'),('4 fingers swipe up','original'),('four fingers down and hold','all windows'),('gesture for minimize all','across workspaces'),('gesture for restore all','original'),('swipe and hold','0.55')]:
    result=sequence.run(question,Mock(side_effect=AssertionError))
    assert expected in result,(question,result)
print('Gesture help passed')
