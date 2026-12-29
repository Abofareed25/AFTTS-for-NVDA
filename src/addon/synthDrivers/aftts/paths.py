# AF TTS for NVDA - file locations.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import os

import globalVars


def _configPath():
	try:
		return globalVars.appArgs.configPath
	except Exception:
		base = os.environ.get("APPDATA") or os.path.expanduser("~")
		return os.path.join(base, "nvda")


def dataDir():
	d = os.path.join(_configPath(), "afTTS")
	try:
		os.makedirs(d, exist_ok=True)
	except Exception:
		pass
	return d


def voicesDir():
	d = os.path.join(dataDir(), "voices")
	try:
		os.makedirs(d, exist_ok=True)
	except Exception:
		pass
	return d


def sharedDir():
	"""Files shared by several voices, such as a vocoder or an English lexicon."""
	d = os.path.join(dataDir(), "shared")
	try:
		os.makedirs(d, exist_ok=True)
	except Exception:
		pass
	return d


def rhvoiceVoicesDir():
	"""Voice packs he imports for the RHVoice engine (Fasih) live here, not inside the add-on."""
	d = os.path.join(dataDir(), "rhvoice-voices")
	try:
		os.makedirs(d, exist_ok=True)
	except Exception:
		pass
	return d


def runtimeDir():
	d = os.path.join(dataDir(), "runtime")
	try:
		os.makedirs(d, exist_ok=True)
	except Exception:
		pass
	return d


def samplesDir():
	"""Samples that ship inside the add-on."""
	return os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")


def vendorDir():
	return os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")


def cacheFile():
	return os.path.join(dataDir(), "voices-cache.json")


def tempDir():
	d = os.path.join(dataDir(), "tmp")
	try:
		os.makedirs(d, exist_ok=True)
	except Exception:
		pass
	return d
