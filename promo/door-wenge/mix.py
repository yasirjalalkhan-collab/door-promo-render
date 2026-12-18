"""Places each voice line at its start time (sped up slightly only if it would run long),
lays it over the music and muxes with the video.
usage: python mix.py VIDEO.mp4 VOICEDIR MUSIC.wav OUT.mp4"""
import sys, os, subprocess, json
from timeline import VOICE

video, vdir, music, out = sys.argv[1:5]


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", p],
                       capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])


inputs, filt, labels = ["-i", video, "-i", music], [], []
prev_end = 0.0
for i, (vid, st, end, _) in enumerate(VOICE):
    raw = os.path.join(vdir, vid + ".wav")
    p = os.path.join(vdir, vid + "_trim.wav")      # cut silence at both ends of each line
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.08", p], check=True)
    d = dur(p)
    st = max(st, prev_end + 0.25)            # never let two lines overlap
    tempo = 1.12                             # one even pace for the whole voice-over, so it fits 30 s
    prev_end = st + d / tempo
    print(f"{vid}: start {st:.2f}s, length {d / tempo:.2f}s", flush=True)
    inputs += ["-i", p]
    k = i + 2
    filt.append(f"[{k}:a]atempo={tempo:.3f},aresample=48000,adelay={int(st * 1000)}|{int(st * 1000)},apad[v{i}]")
    labels.append(f"[v{i}]")
if prev_end > 29.9:
    print(f"warning: voice ends at {prev_end:.2f}s", flush=True)
filt.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,volume=1.6[vo]")
filt.append("[1:a]aresample=48000[mu]")
filt.append("[vo][mu]amix=inputs=2:normalize=0:duration=first,atrim=0:30,alimiter=limit=0.95[a]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt),
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", "30",
                "-movflags", "+faststart", out], check=True)
print("final", out)
