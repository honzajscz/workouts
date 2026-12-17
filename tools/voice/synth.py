"""Namluví věty z phrases.json hlasem Piper TTS do voice/<hash>.mp3.

Použití (v CI, viz .github/workflows/pages.yml):
  node tools/voice/phrases.mjs > phrases.json
  python tools/voice/synth.py phrases.json cs_CZ-jirka-medium.onnx _site/voice

Existující nahrávky (třeba z cache) se nepřegenerují, zbylé se smažou.
Vedle nahrávek vznikne index.json se seznamem hashů, podle kterého appka
pozná, co má namluvené.
"""
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from piper_tts import PiperVoice, SynthesisConfig

phrases_file, model, out_dir = sys.argv[1:4]
out = Path(out_dir)
out.mkdir(parents=True, exist_ok=True)
phrases = json.loads(Path(phrases_file).read_text(encoding="utf-8"))

voice = PiperVoice.load(model)
cfg = SynthesisConfig(length_scale=0.92, volume=1.0)
wanted = set()
made = 0
with tempfile.TemporaryDirectory() as tmp:
    for p in phrases:
        mp3 = out / f"{p['hash']}.mp3"
        wanted.add(mp3.name)
        if mp3.exists():
            continue
        wav = Path(tmp) / "x.wav"
        with wave.open(str(wav), "wb") as wf:
            voice.synthesize_wav(p["text"], wf, syn_config=cfg)
        # mono 22 kHz, malý datový tok; ořez ticha na začátku
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav),
             "-af", "silenceremove=start_periods=1:start_threshold=-50dB",
             "-ac", "1", "-ar", "22050", "-b:a", "48k", str(mp3)],
            check=True)
        made += 1

for f in out.glob("*.mp3"):
    if f.name not in wanted:
        f.unlink()
(out / "index.json").write_text(
    json.dumps({"voice": Path(model).stem, "clips": sorted(p["hash"] for p in phrases)}),
    encoding="utf-8")
print(f"{len(phrases)} vět, nově namluveno {made}")
