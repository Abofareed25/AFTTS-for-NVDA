# AF TTS for NVDA - the neural voices (sherpa-onnx).
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import glob
import os
from collections import OrderedDict

from logHandler import log

from . import catalog, paths, runtime, store

_MAX_LOADED = 2


class NeuralError(Exception):
	pass


def rateToSpeed(rate):
	"""NVDA's 0-100 rate to a speed factor, where 50 is normal speech."""
	try:
		rate = float(rate)
	except (TypeError, ValueError):
		rate = 50.0
	if rate <= 50:
		return 0.55 + (rate / 50.0) * 0.45
	return 1.0 + ((rate - 50.0) / 50.0) * 1.4


def _first(folder, *names):
	for name in names:
		path = os.path.join(folder, name)
		if os.path.isfile(path):
			return path
	return ""


def _globFirst(folder, pattern):
	matches = sorted(glob.glob(os.path.join(folder, pattern)))
	return matches[0] if matches else ""


def _modelFile(folder):
	"""The main network of a model folder, preferring the int8 build."""
	for pattern in ("*.int8.onnx", "model.onnx", "*.onnx"):
		found = _globFirst(folder, pattern)
		if found:
			return found
	return ""


def _espeakData(folder):
	path = os.path.join(folder, "espeak-ng-data")
	return path if os.path.isdir(path) else ""


def _lexicon(folder, sharedName=None):
	inside = _globFirst(folder, "lexicon*.txt") or _first(folder, "lexicon.txt")
	if inside:
		return inside
	if sharedName:
		shared = os.path.join(paths.sharedDir(), catalog.SHARED[sharedName][1])
		if os.path.isfile(shared):
			return shared
	return ""


_pocket = {}


def _pocketReference():
	"""The voice PocketTTS speaks with: kyutai's Loona clip, shipped in data/ (CC BY 4.0, credited in NOTICE.txt)."""
	if "data" in _pocket:
		return _pocket["data"]
	import wave

	path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "pocket-reference.wav")
	with wave.open(path, "rb") as handle:
		rate = handle.getframerate()
		frames = handle.readframes(handle.getnframes())
	import array

	samples = array.array("h")
	samples.frombytes(frames[: len(frames) // 2 * 2])
	values = [value / 32768.0 for value in samples]
	_pocket["data"] = (values, rate)
	return _pocket["data"]


class NeuralEngine:
	def __init__(self):
		self._loaded = OrderedDict()
		self._error = None

	def available(self):
		return runtime.available()

	def error(self):
		return self._error or runtime.error()

	def folder(self, voice):
		return store.voiceDir(voice)

	def isUsable(self, voice):
		return store.isInstalled(voice) and os.path.isdir(self.folder(voice))

	def _build(self, voice):
		sherpa = runtime.load()
		if sherpa is None:
			raise NeuralError(self.error() or "The neural engine is not available.")
		folder = self.folder(voice)
		if not os.path.isdir(folder):
			raise NeuralError("The voice folder is missing: %s" % folder)
		kind = voice.kind
		modelCfg = sherpa.OfflineTtsModelConfig(num_threads=max(1, min(2, (os.cpu_count() or 2) // 2)))
		if kind == "vits":
			model = _modelFile(folder)
			tokens = _first(folder, "tokens.txt")
			if not model or not tokens:
				raise NeuralError("The voice is incomplete (no model or tokens).")
			modelCfg.vits = sherpa.OfflineTtsVitsModelConfig(
				model=model,
				tokens=tokens,
				lexicon=_lexicon(folder),
				data_dir=_espeakData(folder),
			)
		elif kind == "kokoro":
			model = _first(folder, "model.onnx") or _modelFile(folder)
			tokens = _first(folder, "tokens.txt")
			voices = _first(folder, "voices.bin")
			if not model or not tokens or not voices:
				raise NeuralError("The voice is incomplete (no model, voices or tokens).")
			modelCfg.kokoro = sherpa.OfflineTtsKokoroModelConfig(
				model=model,
				voices=voices,
				tokens=tokens,
				lexicon=_lexicon(folder, "lexicon-en-us"),
				data_dir=_espeakData(folder),
			)
		elif kind == "kitten":
			model = _first(folder, "model.onnx") or _modelFile(folder)
			tokens = _first(folder, "tokens.txt")
			voices = _first(folder, "voices.bin")
			if not model or not tokens or not voices:
				raise NeuralError("The voice is incomplete (no model, voices or tokens).")
			modelCfg.kitten = sherpa.OfflineTtsKittenModelConfig(
				model=model,
				voices=voices,
				tokens=tokens,
				data_dir=_espeakData(folder),
			)
		elif kind == "matcha":
			acoustic = _first(folder, "model-steps-3.onnx") or _modelFile(folder)
			tokens = _first(folder, "tokens.txt")
			vocoder = os.path.join(paths.sharedDir(), catalog.SHARED["vocos"][1])
			if not os.path.isfile(vocoder):
				raise NeuralError("The vocoder this voice needs is not downloaded.")
			if not acoustic or not tokens:
				raise NeuralError("The voice is incomplete.")
			modelCfg.matcha = sherpa.OfflineTtsMatchaModelConfig(
				acoustic_model=acoustic,
				vocoder=vocoder,
				tokens=tokens,
				lexicon=_lexicon(folder, "lexicon-en-us"),
			)
		elif kind == "supertonic":
			modelCfg.supertonic = sherpa.OfflineTtsSupertonicModelConfig(
				duration_predictor=_globFirst(folder, "duration_predictor*.onnx"),
				text_encoder=_globFirst(folder, "text_encoder*.onnx"),
				vector_estimator=_globFirst(folder, "vector_estimator*.onnx"),
				vocoder=_globFirst(folder, "vocoder*.onnx"),
				tts_json=_first(folder, "tts.json"),
				unicode_indexer=_first(folder, "unicode_indexer.bin"),
				voice_style=_first(folder, "voice.bin"),
			)
		elif kind == "pocket":
			modelCfg.pocket = sherpa.OfflineTtsPocketModelConfig(
				lm_flow=_globFirst(folder, "lm_flow*.onnx"),
				lm_main=_globFirst(folder, "lm_main*.onnx"),
				encoder=_globFirst(folder, "encoder*.onnx"),
				decoder=_globFirst(folder, "decoder*.onnx"),
				text_conditioner=_globFirst(folder, "text_conditioner*.onnx"),
				vocab_json=_first(folder, "vocab.json"),
				token_scores_json=_first(folder, "token_scores.json"),
			)
		else:
			raise NeuralError("Unknown engine: %s" % kind)
		config = sherpa.OfflineTtsConfig(model=modelCfg, max_num_sentences=1)
		if not config.validate():
			raise NeuralError("The voice files did not pass the engine's own check.")
		return sherpa.OfflineTts(config)

	def tts(self, voice):
		key = voice.key
		if key in self._loaded:
			self._loaded.move_to_end(key)
			return self._loaded[key]
		engine = self._build(voice)
		self._loaded[key] = engine
		while len(self._loaded) > _MAX_LOADED:
			oldKey, _old = self._loaded.popitem(last=False)
			log.debug("AF TTS: unloaded voice %s" % oldKey)
		return engine

	def unload(self, key=None):
		if key is None:
			self._loaded.clear()
		else:
			self._loaded.pop(key, None)

	def synth(self, voice, text, rate=50, sid=0):
		"""Synthesize text with a downloaded voice. Returns (samples, sampleRate)."""
		sherpa = runtime.load()
		if sherpa is None:
			raise NeuralError(self.error() or "The neural engine is not available.")
		engine = self.tts(voice)
		gen = sherpa.GenerationConfig()
		try:
			gen.sid = int(max(0, min(sid, max(0, voice.speakers - 1))))
		except Exception:
			gen.sid = 0
		gen.speed = rateToSpeed(rate)
		try:
			gen.silence_scale = 0.2
		except Exception:
			pass
		if voice.kind == "pocket":
			# PocketTTS speaks in a voice it is given: kyutai's Loona clip, shipped with the add-on (CC BY 4.0).
			reference, referenceRate = _pocketReference()
			audio = engine.generate(text, "", reference, referenceRate, rateToSpeed(rate), 4)
		else:
			audio = engine.generate(text, gen)
		samples = getattr(audio, "samples", None)
		if not samples:
			raise NeuralError("The voice produced no sound for this text.")
		return samples, int(getattr(audio, "sample_rate", 22050))
