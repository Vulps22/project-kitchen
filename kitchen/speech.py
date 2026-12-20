from pathlib import Path

import numpy as np
import sherpa_onnx

RATE = 16000
CUT_WORD = "next"
EDGES = ".,!?;:\"' "


def _model_file(folder, part):
    found = sorted(Path(folder).glob(f"{part}*.onnx"))
    if not found:
        raise FileNotFoundError(f"no {part} model in {folder}")
    return str(found[0])


def _is_cut(word):
    return word.strip(EDGES).lower() == CUT_WORD


def _tidy(words):
    return " ".join(words).strip(EDGES)


class Hearing:
    def __init__(self, model_dir):
        self.recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
            encoder=_model_file(model_dir, "encoder"),
            decoder=_model_file(model_dir, "decoder"),
            joiner=_model_file(model_dir, "joiner"),
            tokens=str(Path(model_dir) / "tokens.txt"),
            num_threads=2,
            sample_rate=RATE,
            decoding_method="greedy_search",
            enable_endpoint_detection=True,
            rule1_min_trailing_silence=2.4,
            rule2_min_trailing_silence=0.8,
            rule3_min_utterance_length=20.0,
        )
        self.stream = self.recognizer.create_stream()
        self.kept = []
        self.taken = 0
        self.held = False

    def feed(self, pcm):
        samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
        self.stream.accept_waveform(RATE, samples)
        return self._hear()

    def hold(self):
        self.kept = []
        self.taken = len(self.recognizer.get_result(self.stream).split())
        self.held = True
        return self._hear()

    def replace(self, text):
        current = self.recognizer.get_result(self.stream).split()
        self.kept = text.split() + self.kept + current[self.taken:]
        self.taken = len(current)
        self.held = False
        return self._hear()

    def finish(self):
        self.stream.input_finished()
        heard, lines = self._hear()
        if heard:
            lines.append(heard)
        return "", lines

    def _hear(self):
        while self.recognizer.is_ready(self.stream):
            self.recognizer.decode_stream(self.stream)
        current = self.recognizer.get_result(self.stream).split()
        pending = self.kept + current[self.taken:]
        lines, start = [], 0
        for n, word in enumerate([] if self.held else pending):
            if _is_cut(word):
                if line := _tidy(pending[start:n]):
                    lines.append(line)
                start = n + 1
        if start <= len(self.kept):
            self.kept = self.kept[start:]
        else:
            self.taken += start - len(self.kept)
            self.kept = []
        if self.recognizer.is_endpoint(self.stream):
            self.kept += current[self.taken:]
            self.taken = 0
            self.recognizer.reset(self.stream)
        return _tidy(self.kept + current[self.taken:]), lines
