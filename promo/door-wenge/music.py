"""Soft ambient pad, no melody or rhythm (generated, so no licence issues).
usage: python music.py OUT.wav [seconds]"""
import sys, wave
import numpy as np

out = sys.argv[1]
dur = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
sr = 48000
t = np.arange(int(sr * dur)) / sr
rng = np.random.default_rng(7)
sig = np.zeros_like(t)
for f, a in [(73.42, 0.9), (110.0, 0.7), (146.83, 0.5), (220.0, 0.35), (277.18, 0.22), (329.63, 0.18)]:
    for det in (-0.12, 0.12):              # two slightly detuned voices -> slow chorus
        ph = rng.uniform(0, 2 * np.pi)
        lfo = 0.6 + 0.4 * np.sin(2 * np.pi * rng.uniform(0.03, 0.08) * t + rng.uniform(0, 6))
        sig += a * lfo * np.sin(2 * np.pi * (f + det) * t + ph)
# gentle air: low-passed noise
n = rng.standard_normal(len(t))
k = np.ones(400) / 400
sig += 0.15 * np.convolve(n, k, mode="same") * 8
fade = np.minimum(1, t / 2.5) * np.minimum(1, (dur - t) / 3.0)
sig *= fade
sig /= np.abs(sig).max()
sig *= 10 ** (-24 / 20)                    # quiet: about -24 dBFS peak
st = np.stack([sig, np.roll(sig, 240)], 1)  # tiny stereo width
pcm = (st * 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
print("music", out)
