import tamil_lap as ta,context8,assistant
from unittest.mock import Mock
for text,expected in [('பேட்டரி எவ்வளவு?','battery'),('குரோம் திற','chrome'),('Chrome ஓபன் பண்ணு','chrome'),('பணியிடம் ஏழு','workspace 7'),('சத்தம் ஐம்பது','volume 50'),('கணினியை அணை','power off'),('கணினியை அணைக்க வேண்டாம்','கணினியை அணைக்க வேண்டாம்'),('what time is it','what time is it')]:
    assert ta.command(text)==expected,(text,ta.command(text))
assert ta.reply('இல்லை')=='no' and ta.reply('ஆமாம்')=='yes'
ask=Mock(return_value='வணக்கம்')
context8.converse('தமிழில் பேசு',ask,None)
assert 'Tamil' in ask.call_args.args[0]
for text in ['Hello','வணக்கம்','Hello again']:
    rate,a=assistant.synthesize(text)
    assert len(a)>5000 and any(a)
print('Tamil input, chat routing and voice switching passed')
