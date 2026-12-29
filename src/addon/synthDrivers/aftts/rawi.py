# AF TTS for NVDA - Arabic vowel marks through Rawi.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# Rawi is the diacritizer that ships with Fasih (Riad Assoum, GPL-3.0,
# https://github.com/riadassoum/Fasih). Its library and model are bundled here
# unmodified, with the licence of that project, and are called through ctypes.
#
# Rawi does not return text: it returns one class number per character, which
# this module turns into the vowel mark for that letter through the vocabulary
# the model ships with. When the library cannot be loaded or answers with a
# stop, the caller falls back to the built-in rule so Arabic speech never stops.

import ctypes
import json
import os
import threading

from logHandler import log

from . import paths, textproc

_lock = threading.Lock()
_engine = None
_failed = False
_tried = False

# Letters the model was trained without; they are given to it as their plain
# form, while the marks go back on the letter the user actually typed.
_HAMZA = {
	"\u0623": "\u0627",  # أ
	"\u0625": "\u0627",  # إ
	"\u0622": "\u0627",  # آ
	"\u0671": "\u0627",  # ٱ
	"\u0624": "\u0648",  # ؤ
	"\u0626": "\u064A",  # ئ
}


class _Rawi:
	def __init__(self):
		base = os.path.join(paths.vendorDir(), "rawi")
		library = os.path.join(base, "rawi.dll")
		model = os.path.join(base, "rawi_fasih.rawn")
		vocabPath = os.path.join(base, "vocab.json")
		for path in (library, model, vocabPath):
			if not os.path.isfile(path):
				raise OSError("Rawi is missing %s" % os.path.basename(path))
		with open(vocabPath, "r", encoding="utf-8") as f:
			vocab = json.load(f)
		self.charToId = vocab["char_to_idx"]
		self.idxToDiac = {}
		for mark, index in vocab["diac_to_idx"].items():
			self.idxToDiac[int(index)] = mark
		self.unk = int(self.charToId.get("<UNK>", 1))
		lib = ctypes.CDLL(library)
		lib.rawi_open.argtypes = (ctypes.c_wchar_p,)
		lib.rawi_open.restype = ctypes.c_int
		lib.rawi_run.argtypes = (ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int)
		lib.rawi_run.restype = ctypes.c_int
		lib.rawi_stop.argtypes = ()
		lib.rawi_stop.restype = None
		if not lib.rawi_open(model):
			raise OSError("Rawi could not load its model")
		self._lib = lib

	def _ids(self, text):
		out = []
		for ch in text:
			index = self.charToId.get(ch)
			if index is None:
				index = self.charToId.get(_HAMZA.get(ch, ch), self.unk)
			out.append(int(index))
		return out

	def diacritize(self, text):
		ids = self._ids(text)
		n = len(ids)
		if not n:
			return text
		given = (ctypes.c_int64 * n)(*ids)
		classes = (ctypes.c_int32 * n)()
		confidence = (ctypes.c_float * n)()
		result = 1
		for attempt in range(4):
			result = self._lib.rawi_run(given, n, classes, confidence, 1 if attempt < 3 else 0)
			if result != 1:
				break
		if result != 0:
			return None
		out = []
		for position, ch in enumerate(text):
			out.append(ch)
			mark = self.idxToDiac.get(int(classes[position]), "")
			if mark:
				out.append(mark)
		return "".join(out)

	def close(self):
		try:
			self._lib.rawi_stop()
		except Exception:
			pass


def _getEngine():
	global _engine, _failed, _tried
	if _engine is not None:
		return _engine
	if _failed or _tried:
		return None
	_tried = True
	try:
		_engine = _Rawi()
		log.info("AF TTS: Rawi is ready")
	except Exception:
		_failed = True
		log.warning("AF TTS: Rawi is not available", exc_info=True)
	return _engine


def available():
	return _getEngine() is not None


def diacritize(text):
	"""Add vowel marks with Rawi. Returns None when Rawi could not answer."""
	if not text or not textproc.hasArabic(text):
		return text
	engine = _getEngine()
	if engine is None:
		return None
	plain = textproc.stripTashkeel(text)
	try:
		with _lock:
			return engine.diacritize(plain)
	except Exception:
		log.debugWarning("AF TTS: Rawi failed on this text", exc_info=True)
		return None


def shutdown():
	global _engine
	if _engine is not None:
		_engine.close()
		_engine = None
