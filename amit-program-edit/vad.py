import numpy as np, wave, json, sys
from faster_whisper.vad import get_speech_timestamps, VadOptions
w=wave.open('dl/audio.wav');a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
for ms,pad,th in [(100,50,0.5),(100,40,0.35),(80,50,0.5)]:
    ts=get_speech_timestamps(a,VadOptions(threshold=th,min_silence_duration_ms=ms,speech_pad_ms=pad,min_speech_duration_ms=50))
    sp=[[t['start']/16000,t['end']/16000] for t in ts]
    json.dump(sp,open(f'vad_{ms}_{pad}_{th}.json','w'))
    print(ms,pad,th,len(sp),round(sum(e-s for s,e in sp),2))
