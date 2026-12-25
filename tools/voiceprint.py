"""Guess who speaks a line with no moving mouth (a thought, a radio, someone off screen) from the sound of the voice.

    python -X utf8 tools/voiceprint.py        print how often the guess is right on lines whose speaker the mouths give
Model: 3D-Speaker CAM++ (Apache-2.0), used while extracting only. Fetch it once:
    hf download csukuangfj/speaker-embedding-models 3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx --local-dir work/models
"""
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
import speakers  # noqa: E402
from transcribe import RATE, load  # noqa: E402
from voice import OUT  # noqa: E402

MODEL = OUT.parent / "models/3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx"
FRAME, STEP, FFT, MELS = 400, 160, 512, 80
MIN_LINES = 8  # a character with fewer sure lines is not a candidate


def mel_bank():
    mel = lambda f: 1127 * np.log(1 + f / 700)  # noqa: E731
    points = np.linspace(mel(20), mel(RATE / 2), MELS + 2)
    bins = mel(np.arange(FFT // 2) * RATE / FFT)
    up = (bins - points[:-2, None]) / (points[1:-1] - points[:-2])[:, None]
    down = (points[2:, None] - bins) / (points[2:] - points[1:-1])[:, None]
    return np.maximum(0, np.minimum(up, down)).astype(np.float32)


BANK = mel_bank()
POVEY = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(FRAME) / (FRAME - 1))) ** 0.85


def features(audio):
    """Kaldi-style log mel energies, mean removed"""
    n = 1 + (len(audio) - FRAME) // STEP
    frames = audio[np.arange(FRAME) + STEP * np.arange(n)[:, None]] * 32768.0
    frames = frames - frames.mean(1, keepdims=True)
    frames = np.concatenate([frames[:, :1] * .03, frames[:, 1:] - .97 * frames[:, :-1]], 1) * POVEY
    power = np.abs(np.fft.rfft(frames, FFT)[:, :FFT // 2]) ** 2
    logs = np.log(np.maximum(power @ BANK.T, 1.2e-7))
    return (logs - logs.mean(0)).astype(np.float32)


def prints(pieces):
    """unit vectors for [(clip id, start, end)]"""
    import onnxruntime
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 1
    net = onnxruntime.InferenceSession(str(MODEL), options, providers=["CPUExecutionProvider"])
    name = net.get_inputs()[0].name
    audio = {c: load(OUT / f"{c}.wav") for c in {p[0] for p in pieces}}

    def one(piece):
        c, a, b = piece
        x = audio[c][int(a * RATE):int(b * RATE)]
        v = net.run(None, {name: features(np.resize(x, max(len(x), RATE // 2)))[None]})[0][0]
        return v / np.linalg.norm(v)
    with ThreadPoolExecutor(8) as pool:
        return np.stack(list(pool.map(one, pieces)))


class Voices:
    """Average voice per character from sure lines"""

    def __init__(self, vectors, who):
        who = np.array(who)
        self.names = sorted(n for n, k in Counter(who.tolist()).items() if k >= MIN_LINES and n != "?")
        self.means = np.stack([vectors[who == n].mean(0) for n in self.names])
        self.means /= np.linalg.norm(self.means, axis=1, keepdims=True)

    def guess(self, vectors, allowed=None):
        """[(name, similarity, lead over the next name)]"""
        out = []
        for i, row in enumerate(vectors @ self.means.T):
            if allowed and allowed[i]:
                row = np.where([n in allowed[i] for n in self.names], row, -1)
            order = row.argsort()[::-1]
            out.append((self.names[order[0]], float(row[order[0]]), float(row[order[0]] - row[order[1]])))
        return out


def sure_lines(limit=None):
    """[(clip, start, end)], [who] of mouth stretches longer than a second"""
    from transcript import mouths
    pieces, who = [], []
    for cid in sorted(speakers.all_clips())[:limit]:
        for a, b, w in mouths(cid):
            if b - a >= 1 and w != "?":
                pieces.append((cid, a, b))
                who.append(w)
    return pieces, who


if __name__ == "__main__":
    pieces, who = sure_lines()
    rng = np.random.default_rng(0)
    pick = np.sort(rng.permutation(len(pieces))[:2400])
    pieces, who = [pieces[i] for i in pick], [who[i] for i in pick]
    vectors, half = prints(pieces), rng.permutation(len(pieces)) < len(pieces) // 2
    voices = Voices(vectors[half], [w for w, h in zip(who, half) if h])
    test = [w for w, h in zip(who, half) if not h]
    got = voices.guess(vectors[~half])
    print(f"{len(test)} lines held out, right: {np.mean([g[0] == w for g, w in zip(got, test)]):.1%}")
    for lead in (.05, .1, .15, .2):
        sure = [(g[0] == w) for g, w in zip(got, test) if g[2] >= lead]
        print(f"  lead {lead}: {len(sure) / len(test):.0%} of lines, right {np.mean(sure):.1%}")
    print(Counter((w, g[0]) for g, w in zip(got, test) if g[0] != w).most_common(12))
