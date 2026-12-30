"""Decode voice clips named by @V codes to WAV, and optionally transcribe them, to settle name readings and speakers.

    python -X utf8 tools/voice.py K_a0002100 K_c0003120 --out work/voice [--asr large-v3]

A clip is the name after "@V" (channel letter optional). Needs work/disc/tree (tools/unpack.py). The .FAT gives each
clip's first sector and length word; sectors are 2,336 bytes (8-byte subheader, 128-byte XA sound groups)."""
import argparse
import struct
import wave
from pathlib import Path

import nfp

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
K0, K1 = (0, 60, 115, 98), (0, 0, -52, -55)


def index():
    out = {}
    for n in ("XA0000", "XA0003"):
        raw = (TREE / f"{n}.FAT").read_bytes()
        for name, start, word in nfp.entries(raw):
            out[name.split(".")[0].upper()] = (n, start, word)
    return out


def decode(data, rate_stereo):
    """One sector's 18 sound groups of 4-bit ADPCM. State carries across sectors in `rate_stereo`."""
    hist, stereo, out = rate_stereo
    for g in range(18):
        grp = data[8 + g * 128: 8 + g * 128 + 128]
        for unit in range(8):
            head = grp[4 + unit]
            shift, filt = head & 15, head >> 4 & 3
            ch = unit & 1 if stereo else 0
            a, b = hist[ch]
            for i in range(28):
                byte = grp[16 + i * 4 + unit // 2]
                nib = byte >> 4 if unit & 1 else byte & 15
                nib = nib - 16 if nib > 7 else nib
                s = ((nib << 12) >> shift if shift < 13 else 0) + ((a * K0[filt] + b * K1[filt] + 32) >> 6)
                s = max(-32768, min(32767, s))
                out[ch].append(s)
                a, b = s, a
            hist[ch] = [a, b]


def clip(entry, path, limit=2000):
    archive, start, word = entry
    channel = word >> 24
    with open(TREE / f"VOICE/{archive}.STR", "rb") as f:
        f.seek(start * 32 * 2336)  # start counts 32-channel interleave blocks
        state, rate, blocks = None, 37800, 0
        for _ in range(limit):
            sec = f.read(2336)
            if len(sec) < 2336:
                break
            _, chan, mode, coding = sec[:4]
            if chan != channel or not mode & 4:
                continue
            if state is None:
                state = ([[0, 0], [0, 0]], bool(coding & 1), ([], []))
                rate = 18900 if coding & 4 else 37800
            decode(sec, state)
            blocks += 1
            if mode & 0x81 or blocks >= word & 0xFFFF:
                break
    if state is None:
        raise SystemExit(f"no audio for {entry}")
    pcm = state[2][0]
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack(f"<{len(pcm)}h", *pcm))
    return len(pcm) / rate


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--out", type=Path, default=ROOT / "work/voice")
    ap.add_argument("--asr", help="faster-whisper model name")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    table, done = index(), []
    for name in a.clips:
        key = name.upper()[-8:]
        if key not in table:
            print(name, "not in the FAT")
            continue
        path = a.out / f"{key}.wav"
        print(name, table[key], f"{clip(table[key], path):.1f}s")
        done.append(path)
    if a.asr:
        import subprocess
        import numpy as np
        from faster_whisper import WhisperModel
        model = WhisperModel(a.asr, device="cpu", compute_type="int8")
        for path in done:
            # own resample: faster-whisper 1.2.1's decoder calls PyAV with an argument newer PyAV dropped
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ar", "16000", "-ac", "1", "-f", "f32le",
                                  "-"], stdout=subprocess.PIPE, check=True).stdout
            segs, _ = model.transcribe(np.frombuffer(raw, np.float32), language="ja", beam_size=5,
                                       initial_prompt="ぜんぶ、ひらがなだけで、かいて、います。なまえも、ひらがなです。")
            print(path.stem, "".join(s.text for s in segs))


if __name__ == "__main__":
    main()
