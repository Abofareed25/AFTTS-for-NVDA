# AF TTS for NVDA - Arabic vowel marks through Barq.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# Barq is the diacritization library by Planet BlindTech (GPL-3.0,
# https://github.com/PlanetBlindTech/barq). Its Windows library and model are
# shipped inside the add-on and called through ctypes. If Barq cannot be
# loaded, the built-in rule of thumb in textproc is used instead, so Arabic
# speech never stops.

import ctypes
import os
import threading

from logHandler import log

from . import paths, textproc

_lock = threading.Lock()
_engine = None
_failed = False
_tried = False


class _BarqEngine:
	def __init__(self):
		base = os.path.join(paths.vendorDir(), "barq")
		library = os.path.join(base, "barq.dll")
		if not os.path.isfile(library):
			raise OSError("barq.dll is missing")
		model = os.path.join(base, "barq.tash")
		if not os.path.isfile(model):
			raise OSError("barq.tash is missing")
		lib = ctypes.CDLL(library)
		lib.tashkeel_create.argtypes = [ctypes.c_char_p]
		lib.tashkeel_create.restype = ctypes.c_void_p
		lib.tashkeel_destroy.argtypes = [ctypes.c_void_p]
		lib.tashkeel_destroy.restype = None
		lib.tashkeel_diacritize.argtypes = [
			ctypes.c_void_p,
			ctypes.c_char_p,
			ctypes.c_size_t,
			ctypes.POINTER(ctypes.c_size_t),
		]
		lib.tashkeel_diacritize.restype = ctypes.c_void_p
		lib.tashkeel_free_str.argtypes = [ctypes.c_void_p]
		lib.tashkeel_free_str.restype = None
		handle = lib.tashkeel_create(model.encode("utf-8"))
		if not handle:
			raise OSError("Barq could not load its model")
		self._lib = lib
		self._handle = handle

	def diacritize(self, text):
		data = text.encode("utf-8")
		size = ctypes.c_size_t(0)
		pointer = self._lib.tashkeel_diacritize(self._handle, data, len(data), ctypes.byref(size))
		if not pointer:
			return text
		try:
			out = ctypes.string_at(pointer, size.value)
		finally:
			self._lib.tashkeel_free_str(pointer)
		try:
			return out.decode("utf-8")
		except UnicodeDecodeError:
			return text

	def close(self):
		try:
			self._lib.tashkeel_destroy(self._handle)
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
		_engine = _BarqEngine()
		log.info("AF TTS: Barq is ready")
	except Exception:
		_failed = True
		log.warning("AF TTS: Barq is not available", exc_info=True)
	return _engine


def available():
	return _getEngine() is not None


def diacritize(text, mode):
	"""Add vowel marks to Arabic text. mode: barq, basic, both."""
	if not text or not textproc.hasArabic(text):
		return text
	mode = mode or "off"
	if mode in ("rawi", "combined"):
		from . import rawi

		result = rawi.diacritize(text)
		if result:
			return result
		if mode == "rawi":
			return textproc.basicTashkeel(text)
	if mode in ("barq", "both", "combined"):
		engine = _getEngine()
		if engine is not None:
			try:
				with _lock:
					result = engine.diacritize(text)
				if result and result != text:
					return result
			except Exception:
				log.debugWarning("AF TTS: Barq failed on this text", exc_info=True)
	if mode in ("basic", "both", "combined", "barq"):
		return textproc.basicTashkeel(text)
	return text


def shutdown():
	global _engine
	if _engine is not None:
		_engine.close()
		_engine = None
