# AF TTS for NVDA - the engines Fasih carries: TinyVoca, Phonon and Cadence Pulse.
# The engine modules live in vendor/tinyvoca/ unmodified; this file starts them, feeds them text and
# hands back the sound, and keeps the one thing they all need: an ONNX Runtime.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import glob
import os
import threading
import zipfile

from logHandler import log

from . import paths

VENDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor", "tinyvoca")
KINDS = ("tinyvoca", "phonon", "cadence")
NAMES = {
	"tinyvoca": "TinyVoca",
	"phonon": "Phonon",
	"cadence": "Cadence Pulse",
}
RATE = 24000

_engines = {}
_lock = threading.Lock()


def baseDir():
	"""Where these engines keep their models and their settings: the user's own folder, beside the voices."""
	d = os.path.join(paths.dataDir(), "tinyvoca")
	try:
		os.makedirs(d, exist_ok=True)
	except Exception:
		pass
	return d


def neuralDir():
	d = os.path.join(paths.dataDir(), "neural")
	try:
		os.makedirs(d, exist_ok=True)
	except Exception:
		pass
	return d


def ensureRuntime():
	"""onnxruntime.dll, which the engine hosts load. It comes out of the sherpa-onnx wheel this add-on already
	carries, so nothing extra is downloaded and nothing new is licensed in. Returns its path, or None."""
	dll = os.path.join(neuralDir(), "onnxruntime.dll")
	if os.path.isfile(dll):
		return dll
	wheels = glob.glob(os.path.join(os.path.dirname(VENDOR), "sherpa_onnx_core-*.whl"))
	for wheel in sorted(wheels, reverse=True):
		try:
			with zipfile.ZipFile(wheel) as archive:
				name = None
				for inside in archive.namelist():
					if inside.endswith("/lib/onnxruntime.dll"):
						name = inside
						break
				if name is None:
					continue
				with archive.open(name) as source, open(dll + ".tmp", "wb") as target:
					while True:
						chunk = source.read(1 << 20)
						if not chunk:
							break
						target.write(chunk)
			os.replace(dll + ".tmp", dll)
		except Exception:
			log.error("AF TTS: could not take onnxruntime from %s" % wheel, exc_info=True)
		if os.path.isfile(dll):
			break
	if not os.path.isfile(dll):
		return None
	_writeRuntimeManifest()
	return dll


def _writeRuntimeManifest():
	"""Tell the engines where their runtime is, in the shape they read it."""
	import json

	target = os.path.join(neuralDir(), "manifest.json")
	try:
		with open(target, encoding="utf-8") as handle:
			manifest = json.load(handle)
	except (OSError, ValueError):
		manifest = {}
	manifest.setdefault("runtime", {})
	manifest["runtime"]["library"] = "onnxruntime.dll"
	try:
		with open(target, "w", encoding="utf-8") as handle:
			json.dump(manifest, handle, ensure_ascii=False, indent=1)
	except OSError:
		log.debugWarning("AF TTS: could not write the runtime manifest", exc_info=True)


def tinyvoca():
	"""TinyVoca's engine, started once and kept."""
	with _lock:
		engine = _engines.get("tinyvoca")
		if engine is None:
			ensureRuntime()
			from .vendor.tinyvoca import tinyvoca as module

			engine = _engines["tinyvoca"] = module.Engine(VENDOR, baseDir())
		return engine


def synth(kind, engineId, text, rate=50, pitch=50, volume=50, cancel=None):
	"""Speak one piece of text with one of these engines. Returns (PCM 16-bit mono, sample rate)."""
	if kind == "tinyvoca":
		engine = tinyvoca()
	elif kind == "phonon":
		engine = _phonon()
	elif kind == "cadence":
		engine = _cadence()
	else:
		raise ValueError(kind)
	blocks = []
	for block in engine.speak(engineId, text, rate, pitch, volume, cancel=cancel):
		if block:
			blocks.append(block)
	return b"".join(blocks), RATE


def _phonon():
	with _lock:
		engine = _engines.get("phonon")
		if engine is None:
			ensureRuntime()
			from .vendor.tinyvoca import phonon

			engine = _engines["phonon"] = phonon.Engine(VENDOR, baseDir())
		return engine


def cadenceDir():
	"""Cadence Pulse keeps its own folder inside this one, so its engine and voice files sit together."""
	d = os.path.join(baseDir(), "cadence")
	try:
		os.makedirs(d, exist_ok=True)
	except Exception:
		pass
	return d


def _cadence():
	with _lock:
		engine = _engines.get("cadence")
		if engine is None:
			from .vendor.tinyvoca import cadence

			engine = _engines["cadence"] = cadence.Engine(VENDOR, cadenceDir())
		return engine


def unload():
	"""Stop what these engines hold: the host processes end with NVDA, but a voice change should not keep a model."""
	with _lock:
		for engine in _engines.values():
			for attribute in ("hosts", "hosts2"):
				hosts = getattr(engine, attribute, None)
				if not isinstance(hosts, dict):
					continue
				for host in list(hosts.values()):
					for name in ("close", "stop", "kill"):
						method = getattr(host, name, None)
						if callable(method):
							try:
								method()
							except Exception:
								pass
							break
				hosts.clear()
		_engines.clear()
