# AF TTS for NVDA - the TinyVoca models: one model per download, kept in the user's own folder.
# The catalogue of models is the one TinyVoca was tested with (vendor/tinyvoca/tinyvoca_catalog.json),
# each with its publisher, licence and checksum; the models themselves are downloaded on request.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

import hashlib
import json
import os
import threading
import urllib.request

from logHandler import log

from . import extraengines

USER_AGENT = "AFTTS-NVDA/1.0 (+https://github.com/Abofareed25)"
LANGUAGES = ("ar", "en")
_lock = threading.Lock()


class DownloadError(Exception):
	pass


class Cancelled(Exception):
	pass


def baseDir():
	return extraengines.baseDir()


def modelsDir():
	d = os.path.join(baseDir(), "models")
	try:
		os.makedirs(d, exist_ok=True)
	except Exception:
		pass
	return d


def manifestPath():
	return os.path.join(baseDir(), "manifest.json")


def refreshedPath():
	"""The catalogue as the publisher lists it now, once it has been read; the shipped one until then."""
	return os.path.join(baseDir(), "tinyvoca_catalog.json")


def catalogue():
	"""Every model TinyVoca was tested with: the publisher's current list when it has been read, else the shipped one."""
	try:
		with open(refreshedPath(), encoding="utf-8") as handle:
			models = json.load(handle).get("models")
		if models:
			return models
	except (OSError, ValueError, AttributeError):
		pass
	try:
		from .vendor.tinyvoca import tinyvoca

		return tinyvoca.catalogue()
	except Exception:
		log.error("AF TTS: the TinyVoca catalogue could not be read", exc_info=True)
		return []


def saveCatalogue(models):
	"""Keep the list the publisher gave, so a model it adds is offered and can be downloaded."""
	try:
		os.makedirs(baseDir(), exist_ok=True)
		temporary = refreshedPath() + ".tmp"
		with open(temporary, "w", encoding="utf-8") as handle:
			json.dump({"version": 1, "models": models}, handle, ensure_ascii=False)
		os.replace(temporary, refreshedPath())
	except OSError:
		log.debugWarning("AF TTS: could not keep the TinyVoca catalogue", exc_info=True)


def entries(models=None):
	"""{key: entry} for the models this add-on offers: Arabic and English."""
	return {entry["key"]: entry for entry in (models if models is not None else catalogue()) if entry.get("language") in LANGUAGES and entry.get("voices")}


def entryFor(key):
	return entries().get(key)


def modelPath(key):
	return os.path.join(modelsDir(), key + ".onnx")


def _read():
	try:
		with open(manifestPath(), encoding="utf-8") as handle:
			data = json.load(handle)
		if not isinstance(data, dict):
			data = {}
	except (OSError, ValueError):
		data = {}
	for name in ("models", "cal"):
		if not isinstance(data.get(name), dict):
			data[name] = {}
	return data


def _write(data):
	with _lock:
		try:
			os.makedirs(baseDir(), exist_ok=True)
			temporary = manifestPath() + ".tmp"
			with open(temporary, "w", encoding="utf-8") as handle:
				json.dump(data, handle, ensure_ascii=False, indent=1)
			os.replace(temporary, manifestPath())
		except OSError:
			log.debugWarning("AF TTS: could not write the TinyVoca manifest", exc_info=True)


def installed():
	"""{key: entry} of the models whose file is here and whose entry is written."""
	data = _read()
	out = {}
	for key, entry in data["models"].items():
		if isinstance(entry, dict) and entry.get("voices") and os.path.isfile(modelPath(key)):
			out[key] = entry
	return out


def hasModel(key):
	return key in installed()


def urlFor(entry):
	"""Where the publisher keeps the model: Hugging Face, at the revision TinyVoca was tested with."""
	if entry.get("url"):
		return entry["url"]
	repo = entry.get("repo")
	revision = entry.get("revision")
	name = entry.get("file") or "onnx/model.onnx"
	if not repo or not revision:
		return None
	return "https://huggingface.co/%s/resolve/%s/%s" % (repo, revision, name)


def _download(url, target, expected=None, progress=None, cancel=None):
	request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
	digest = hashlib.sha256()
	done = 0
	with urllib.request.urlopen(request, timeout=60) as response:
		total = int(response.headers.get("Content-Length") or 0)
		with open(target, "wb") as handle:
			while True:
				if cancel is not None and cancel.is_set():
					raise Cancelled()
				chunk = response.read(1 << 16)
				if not chunk:
					break
				handle.write(chunk)
				digest.update(chunk)
				done += len(chunk)
				if progress is not None:
					progress(done, total)
	if expected and digest.hexdigest() != expected:
		try:
			os.remove(target)
		except OSError:
			pass
		raise DownloadError("The downloaded model is not the one that was published; nothing was installed.")


def install(voice, progress=None, cancel=None):
	"""Download one model and let every voice it carries be chosen. Each voice keeps its own installed mark."""
	key = voice.engineId.split(":")[1]
	entry = entryFor(key)
	if entry is None:
		raise DownloadError("That TinyVoca voice is no longer in the catalogue.")
	if hasModel(key):
		_mark(voice)
		return
	url = urlFor(entry)
	if not url:
		raise DownloadError("That voice has no download address.")
	target = modelPath(key)
	part = target + ".part"
	try:
		_download(url, part, entry.get("sha256"), progress=progress, cancel=cancel)
		os.replace(part, target)
	except Cancelled:
		_clean(part)
		raise
	except DownloadError:
		_clean(part)
		raise
	except Exception as error:
		_clean(part)
		raise DownloadError("The voice could not be downloaded: %s" % (error,))
	data = _read()
	data["models"][key] = entry
	_write(data)
	_mark(voice)
	log.info("AF TTS: installed the TinyVoca model %s" % key)


def _clean(path):
	try:
		os.remove(path)
	except OSError:
		pass


def _mark(voice):
	"""One file per voice, so a model that carries eight voices can be removed voice by voice."""
	directory = os.path.join(baseDir(), "installed")
	try:
		os.makedirs(directory, exist_ok=True)
		with open(os.path.join(directory, voice.key), "w", encoding="utf-8") as handle:
			handle.write(voice.engineId)
	except OSError:
		log.debugWarning("AF TTS: could not mark the TinyVoca voice %s" % voice.key, exc_info=True)


def _unmark(voice):
	try:
		os.remove(os.path.join(baseDir(), "installed", voice.key))
	except OSError:
		pass


def _markedKeys():
	directory = os.path.join(baseDir(), "installed")
	try:
		return set(os.listdir(directory))
	except OSError:
		return set()


def hasVoice(voice):
	key = voice.engineId.split(":")[1]
	return hasModel(key) and voice.key in _markedKeys()


def remove(voice):
	"""Remove one voice. Its model stays while another of its voices is still installed."""
	_unmark(voice)
	key = voice.engineId.split(":")[1]
	sameModel = [name for name in _markedKeys() if name.startswith("tv-" + key + "-")]
	if sameModel:
		return
	data = _read()
	data["models"].pop(key, None)
	_write(data)
	_clean(modelPath(key))
	log.info("AF TTS: removed the TinyVoca model %s" % key)


def size(voice):
	key = voice.engineId.split(":")[1]
	try:
		return os.path.getsize(modelPath(key))
	except OSError:
		return 0


def rows(models=None):
	"""One row per voice, in the order the catalogue lists them, for the Download voices page."""
	out = []
	for key, entry in entries(models).items():
		language = entry.get("language")
		title = entry.get("title") or key
		dialect = entry.get("dialect")
		licence = (entry.get("license") or "").upper()
		for index, voice in enumerate(entry.get("voices") or []):
			name = voice.get("style") or ""
			gender = voice.get("gender") or ""
			label = "%s: %s" % (title, name) if name else "%s: voice %d" % (title, index + 1)
			if gender:
				label += " (%s)" % ("female" if gender.upper().startswith("F") else "male")
			note = _("TinyVoca model %s by %s, %s.") % (title, entry.get("author") or _("its author"), licence or _("open licence"))
			if dialect:
				note += " " + _("Reads by its own dialect's rules (%s).") % dialect
			out.append({
				"key": "tv-%s-%s" % (key, voice.get("id") or index),
				"archive": "tv-%s-%s.onnx" % (key, voice.get("id") or index),
				"name": label,
				"lang": language,
				"engineId": "tinyvoca:%s:%s" % (key, voice.get("id") or index),
				"mb": int(round((entry.get("size") or 0) / 1000000.0)),
				"note": note,
				"license": _("%s (tiny-voca models; engine GPL-3.0 from Fasih)") % (licence or _("open licence")),
			})
	return out
