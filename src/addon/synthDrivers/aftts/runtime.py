# AF TTS for NVDA - loading the bundled neural speech runtime.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# The neural voices run on sherpa-onnx (Apache-2.0). Its Windows wheels are kept
# inside the add-on and unpacked on first use into the user's AF TTS folder, so
# that nothing is written next to NVDA itself. One wheel is pure Python for the
# engine, another carries the native library, and a small one is built for each
# Python version NVDA may use; the matching one is chosen at run time.

import os
import sys
import zipfile

from logHandler import log

from . import paths

_state = {"module": None, "error": None, "tried": False}


def _pyTag():
	return "cp%d%d" % (sys.version_info.major, sys.version_info.minor)


def _platformTag():
	if sys.platform == "win32":
		return "win_amd64"
	if sys.platform == "darwin":
		return "macosx"
	return "manylinux"


def _wheelFiles():
	folder = paths.vendorDir()
	try:
		return [os.path.join(folder, n) for n in sorted(os.listdir(folder)) if n.endswith(".whl")]
	except OSError:
		return []


def _chooseWheels():
	"""Pick the wheels this NVDA can use: a native core and a matching Python module."""
	tag = _pyTag()
	platformTag = _platformTag()
	core = None
	module = None
	for path in _wheelFiles():
		name = os.path.basename(path).lower()
		if not name.startswith("sherpa_onnx"):
			continue
		if "-py3-none-" in name and platformTag in name:
			core = path
			continue
		if (tag + "-" + tag) in name and platformTag in name:
			module = path
	return core, module


def _unpack(wheel, target):
	with zipfile.ZipFile(wheel) as z:
		for info in z.infolist():
			name = info.filename
			if name.startswith("sherpa_onnx_core-") and ".data/data/" in name:
				# Files pip would place in the scripts folder; the engine folder has its own copies.
				continue
			z.extract(info, target)


def ensureRuntime():
	"""Unpack the wheels for this Python once. Returns the folder, or None with an error."""
	core, module = _chooseWheels()
	if core is None and module is None:
		_state["error"] = (
			"The neural engine is not available for this version of NVDA (%s). "
			"All other voices still work." % _pyTag()
		)
		return None
	target = os.path.join(paths.runtimeDir(), _pyTag())
	marker = os.path.join(target, ".ready")
	wanted = "%s\n%s\n" % (core or "", module or "")
	fresh = False
	try:
		with open(marker, "r", encoding="utf-8") as f:
			fresh = f.read() == wanted
	except OSError:
		fresh = False
	if not fresh:
		try:
			os.makedirs(target, exist_ok=True)
			if core is not None:
				_unpack(core, target)
			if module is not None:
				_unpack(module, target)
			with open(marker, "w", encoding="utf-8") as f:
				f.write(wanted)
		except Exception as e:
			_state["error"] = "The neural engine could not be unpacked: %s" % (e,)
			log.error("AF TTS: runtime unpack failed", exc_info=True)
			return None
	return target


def load():
	"""Import sherpa_onnx, unpacking it first if needed. Returns the module or None."""
	if _state["module"] is not None:
		return _state["module"]
	if _state["tried"]:
		return None
	_state["tried"] = True
	try:
		import sherpa_onnx  # noqa: F401

		_state["module"] = sherpa_onnx
		return sherpa_onnx
	except Exception:
		pass
	target = ensureRuntime()
	if target is None:
		return None
	if target not in sys.path:
		sys.path.insert(0, target)
	libDir = os.path.join(target, "sherpa_onnx", "lib")
	if os.path.isdir(libDir) and hasattr(os, "add_dll_directory"):
		try:
			os.add_dll_directory(libDir)
		except OSError:
			pass
	try:
		import sherpa_onnx

		_state["module"] = sherpa_onnx
		return sherpa_onnx
	except Exception as e:
		_state["error"] = "The neural engine could not be started: %s" % (e,)
		log.error("AF TTS: sherpa_onnx import failed", exc_info=True)
		return None


def error():
	return _state["error"]


def available():
	return load() is not None
