import wave
import numpy as np

with wave.open("clap_mono.wav", "rb") as wf:
    n_channels = wf.getnchannels()
    sample_width = wf.getsampwidth()
    sample_rate = wf.getframerate()
    n_frames = wf.getnframes()
    raw = wf.readframes(n_frames)

print("channels:", n_channels)
print("sample width:", sample_width)
print("sample rate:", sample_rate)
print("frames:", n_frames)

samples = np.frombuffer(raw, dtype=np.int16)
print(samples[:1000])
print(samples.size)