# AF TTS for NVDA - the speech engines already installed in NVDA.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# Every synthesizer NVDA knows about can be reached from AF TTS, including the
# ones other add-ons install, so their voices can be mixed with AF TTS's own.

import importlib
import json
import time

import synthDriverHandler
from logHandler import log

from . import paths

SKIP = {"aftts", "silence"}
# A cached list older than this is rebuilt, so voices a synthesizer gained in an
# update show up without anyone having to think about it.
CACHE_DAYS = 3

_instances = {}
_snapshot = None


def _signature():
	names = sorted(name for name, _desc in _safeList())
	import buildVersion

	return "|".join(names) + "|" + getattr(buildVersion, "version", "")


def _safeList():
	try:
		return list(synthDriverHandler.getSynthList())
	except Exception:
		log.warning("AF TTS: could not list synthesizers", exc_info=True)
		return []


def driverClass(name):
	try:
		return synthDriverHandler._getSynthDriver(name)
	except Exception:
		pass
	try:
		return importlib.import_module("synthDrivers.%s" % name).SynthDriver
	except Exception:
		log.debugWarning("AF TTS: no driver for %s" % name, exc_info=True)
		return None


def instance(name):
	if name in _instances:
		return _instances[name]
	cls = driverClass(name)
	if cls is None:
		return None
	try:
		obj = cls()
	except Exception:
		log.warning("AF TTS: could not start the %s synthesizer" % name, exc_info=True)
		_instances[name] = None
		return None
	_instances[name] = obj
	return obj


def voicesOf(name):
	obj = instance(name)
	if obj is None:
		return []
	try:
		return [(vid, vinfo) for vid, vinfo in obj.availableVoices.items()]
	except Exception:
		log.debugWarning("AF TTS: no voices for %s" % name, exc_info=True)
		return []


def _readCache():
	try:
		with open(paths.cacheFile(), "r", encoding="utf-8") as f:
			data = json.load(f)
	except Exception:
		return None
	if data.get("signature") != _signature():
		return None
	try:
		age = time.time() - float(data.get("time") or 0)
	except (TypeError, ValueError):
		return None
	if age > CACHE_DAYS * 86400:
		return None
	return data.get("synths")


def _writeCache(synths):
	try:
		with open(paths.cacheFile(), "w", encoding="utf-8") as f:
			json.dump({"signature": _signature(), "time": time.time(), "synths": synths}, f, ensure_ascii=False)
	except Exception:
		pass


def snapshot(refresh=False):
	"""A list of (synthName, description, [(voiceId, displayName, language)])."""
	global _snapshot
	if _snapshot is not None and not refresh:
		return _snapshot
	if not refresh:
		cached = _readCache()
		if cached:
			_snapshot = cached
			return _snapshot
	built = []
	for name, desc in _safeList():
		if name in SKIP:
			continue
		voices = []
		for vid, vinfo in voicesOf(name):
			try:
				display = vinfo.displayName or vid
			except Exception:
				display = vid
			lang = getattr(vinfo, "language", None) or ""
			voices.append([vid, display, lang])
		if voices:
			built.append([name, desc, voices])
	_snapshot = built
	_writeCache(built)
	return _snapshot


def shutdown():
	for name, obj in list(_instances.items()):
		if obj is None:
			continue
		try:
			obj.terminate()
		except Exception:
			pass
	_instances.clear()
