"""English voice lines from Azure Speech (key only from GitHub secrets, never printed).
Tries professional voices in order until one works.
usage: python voice.py OUTDIR"""
import os, sys, time, html, re, urllib.request, urllib.error
from timeline import VOICE

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
key = os.environ["AZURE_SPEECH_KEY"].strip()
region = os.environ["AZURE_SPEECH_REGION"].strip().lower().replace(" ", "")
if len(region) > 30 and len(key) <= 30:
    key, region = region, key.strip().lower().replace(" ", "")
if "://" in region:
    region = region.split("://", 1)[1].split(".", 1)[0]
if not re.fullmatch(r"[a-z0-9]{3,30}", region):
    region = "centralindia"
url = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
VOICES = ["en-US-AndrewMultilingualNeural", "en-US-AndrewNeural", "en-US-GuyNeural", "en-US-DavisNeural"]


def say(voice, text):
    ssml = (f'<speak version="1.0" xml:lang="en-US"><voice name="{voice}">'
            f'<prosody rate="-4%">{html.escape(text)}</prosody></voice></speak>')
    req = urllib.request.Request(url, data=ssml.encode(), method="POST", headers={
        "Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "riff-48khz-16bit-mono-pcm", "User-Agent": "media-tools"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


voice = None
for v in VOICES:
    try:
        data = say(v, VOICE[0][3])
        if len(data) > 20000:
            voice = v
            break
    except urllib.error.HTTPError as e:
        print(v, "HTTP", e.code, flush=True)
if not voice:
    sys.exit("no English voice worked")
print("voice:", voice, flush=True)
for vid, _, _, text in VOICE:
    for attempt in range(3):
        try:
            data = say(voice, text); break
        except urllib.error.HTTPError as e:
            if attempt == 2:
                raise
            time.sleep(3)
    open(os.path.join(out, vid + ".wav"), "wb").write(data)
    print(vid, len(data), flush=True)
