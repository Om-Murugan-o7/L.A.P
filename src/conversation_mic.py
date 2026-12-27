"""Keep the PipeWire route alive without recording playback into the next turn."""
import os,select,threading,subprocess
from contextlib import contextmanager

class ConversationMic:
    def __init__(self,proc):
        self.proc=proc
        self.fd=proc.stdout.fileno()
        self.stop=threading.Event()
        self.thread=None

    def discard(self):
        # Drain during processing/playback so the recorder never backs up.
        while not self.stop.is_set():
            if select.select([self.fd],[],[],.04)[0]:
                if not os.read(self.fd,4096):return

    def pause(self):
        self.stop.clear()
        self.thread=threading.Thread(target=self.discard,daemon=True)
        self.thread.start()

    def resume(self):
        if self.thread:
            self.stop.set()
            self.thread.join()
            self.thread=None

    @contextmanager
    def capture(self,*args,**kwargs):
        self.resume()
        try:
            if self.proc.poll() is not None:
                raise RuntimeError('Microphone unavailable.')
            yield self.proc
        finally:self.pause()

@contextmanager
def connected(target,stream):
    with stream(['pw-record',*target,'--raw','--rate=16000','--channels=1','--format=s16','-'],
                stdout=subprocess.PIPE,bufsize=0) as proc:
        mic=ConversationMic(proc)
        try:yield mic
        finally:mic.resume()
