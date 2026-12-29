# AF TTS for NVDA - the few helpers Fasih's TinyVoca, Phonon and Cadence modules expect from Fasih's
# own neural module. Kept here so those modules can be carried unmodified.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import json
import os

MANIFEST = "manifest.json"

_nvda_espeak = {}


def read_manifest(base):
	"""What is installed in a voice's folder: {"runtime": {...}, "models": {...}}."""
	try:
		with open(os.path.join(base, MANIFEST), encoding="utf-8") as f:
			manifest = json.load(f)
	except (OSError, ValueError):
		manifest = {}
	for key in ("models", "vocoders"):
		manifest.setdefault(key, {})
	manifest.setdefault("runtime", {})
	return manifest


def _present(base, entry):
	name = entry.get("library") or entry.get("file")
	if not name:
		return False
	return os.path.isfile(os.path.join(base, *name.split("/")))


def runtime_library(base, manifest=None):
	"""The ONNX Runtime library a model folder carries, or None."""
	manifest = manifest or read_manifest(base)
	runtime = manifest.get("runtime") or {}
	if not _present(base, runtime):
		return None
	return os.path.join(base, runtime.get("library", "onnxruntime.dll" if os.name == "nt" else "libonnxruntime.so"))


def nvda_espeak(base=None):
	"""NVDA's own eSpeak NG: (library, folder holding espeak-ng-data), or None."""
	if "found" in _nvda_espeak:
		return _nvda_espeak["found"]
	found = None
	try:
		import globalVars

		folder = os.path.join(globalVars.appDir, "synthDrivers")
		library = os.path.join(folder, "espeak.dll")
		data = os.path.join(folder, "espeak-ng-data")
		if os.path.isfile(library) and os.path.isdir(data):
			found = (library, data)
	except Exception:
		found = None
	_nvda_espeak["found"] = found
	return found


def volume_gain(volume):
	"""NVDA's volume (0..100) to a linear gain: 1.0 at 50, on the curve the RHVoice voices follow."""
	v = max(0.0, min(100.0, float(volume)))
	return 0.25 + 0.015 * v if v < 50 else v / 50.0
