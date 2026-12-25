"""Speech recognition of the voice clips: work/voice/ID.wav -> work/voice/asr_NAME.json (docs/re/voice.md).

    python -X utf8 tools/transcribe.py large          Whisper large-v3, prompted with the cast's names
    python -X utf8 tools/transcribe.py anime          litagin/anime-whisper, converted into work/models/anime-whisper
Resumable: clips already in the JSON are skipped. Needs faster-whisper, and an NVIDIA GPU with cuBLAS 12 and cuDNN 9:
    pip install --no-deps --target work/cuda nvidia-cublas-cu12 nvidia-cudnn-cu12
"""
import json
import os
import sys
import time
import wave
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from voice import OUT  # noqa: E402

RATE = 16000
HOP = RATE // 100
WINDOW = 15.0  # seconds; longer windows made the model skip short interjections
NAMES = "ひみつ戦隊メタモルV。新条咲慧、佐山捺紀、南百合麗子、高杜くるみ、友恵もえ子、大紋寺長官、グラムス、アドニス。"
MODELS = {"large": ("large-v3", NAMES), "anime": (str(OUT.parent / "models/anime-whisper"), None)}


def load(path):
    with wave.open(str(path)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def loudness(audio):
    """dB per 10 ms"""
    n = len(audio) // HOP
    return 10 * np.log10((audio[:n * HOP].reshape(n, HOP) ** 2).mean(1) + 1e-10)


def windows(audio):
    """[(start, end)] in seconds, together the whole clip, each at most WINDOW long, cut at the quietest moment"""
    db = np.convolve(loudness(audio), np.ones(25) / 25, "same")
    cuts, end = [0], len(db)
    while end - cuts[-1] > WINDOW * 100:
        lo, hi = cuts[-1] + int(WINDOW * 50), cuts[-1] + int(WINDOW * 100)
        cuts.append(lo + int(db[lo:hi].argmin()))
    cuts.append(end)
    return [(a / 100, b / 100) for a, b in zip(cuts, cuts[1:]) if b > a]


def recognise(pipe, audios, prompt):
    """{clip: [window]}; every window of every clip in one batched run"""
    chunks, owner, at = [], [], 0
    for cid, audio in audios.items():
        for a, b in windows(audio):
            chunks.append({"start": at + a, "end": at + b})
            owner.append((cid, a, b, at))
        at += len(audio) / RATE
    segments, _ = pipe.transcribe(np.concatenate(list(audios.values())), language="ja", initial_prompt=prompt, beam_size=5,
                                  batch_size=6, clip_timestamps=chunks, vad_filter=False, word_timestamps=prompt is not None,
                                  no_repeat_ngram_size=0 if prompt else 5)  # what each model's notes advise
    out = {cid: [{"start": a, "end": b, "text": "", "words": []} for c, a, b, _ in owner if c == cid] for cid in audios}
    for s in segments:
        mid = (s.start + s.end) / 2
        cid, a, b, at = next((o for o in owner if o[3] + o[1] <= mid <= o[3] + o[2]), owner[-1])
        win = next(w for w in out[cid] if w["start"] == a)
        win["text"] += s.text
        win["logprob"], win["no_speech"] = round(s.avg_logprob, 3), round(s.no_speech_prob, 3)
        win["words"] += [[round(w.start - at, 2), round(w.end - at, 2), w.word, round(w.probability, 2)] for w in s.words or []]
    return out


def recogniser(name):
    """{clip: samples} -> {clip: [window]}, with the model loaded"""
    for d in (OUT.parent / "cuda/nvidia").glob("*/bin"):
        os.add_dll_directory(str(d))
        os.environ["PATH"] = str(d) + os.pathsep + os.environ["PATH"]
    from faster_whisper import BatchedInferencePipeline, WhisperModel
    path, prompt = MODELS[name]
    pipe = BatchedInferencePipeline(WhisperModel(path, device="cuda", compute_type="int8_float16"))
    return lambda audios: recognise(pipe, audios, prompt)


def main(name):
    run = recogniser(name)
    file = OUT / f"asr_{name}.json"
    done = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    todo = sorted((p for p in OUT.glob("*.wav") if p.stem not in done), key=lambda p: p.stem)
    t = time.time()
    for i in range(0, len(todo), 20):
        done |= run({p.stem: load(p) for p in todo[i:i + 20]})
        file.write_text(json.dumps(done, ensure_ascii=False, indent=0), encoding="utf-8")
        print(f"{min(i + 20, len(todo))}/{len(todo)} files, {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
