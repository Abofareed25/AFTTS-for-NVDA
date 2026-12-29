# AF TTS for NVDA - the Phonon voices: Gradium's speech model, with the runtime and language packs OnjLouis
# publishes for his Phonon add-on. Nothing of it is packed here: each piece is downloaded on request, from the
# address its publisher gives, and checked against the SHA-256 its publisher publishes for it.
# The models are CC BY-NC 4.0 (Gradium), so they stay outside the GPL-3.0 add-on and their attribution travels
# with every row and in NOTICE.txt.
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
import re
import threading
import urllib.request
import zipfile

from logHandler import log

from . import extraengines

USER_AGENT = "AFTTS-NVDA/1.0 (+https://github.com/Abofareed25)"
RELEASE = "https://api.github.com/repos/OnjLouis/phononNVDA/releases/latest"
PACKS = "https://raw.githubusercontent.com/OnjLouis/phononNVDA/main/addon/data/phonon-language-packs.json"
DOWNLOAD = "https://github.com/OnjLouis/phononNVDA/releases/download/"
BASE_LANGUAGES = ("en", "fr", "de", "es", "pt")
LANGUAGES = ("ar", "en")
LICENCE = "CC BY-NC 4.0 (Gradium phonon-40m-multilingual)"
_lock = threading.Lock()


class DownloadError(Exception):
	pass


class Cancelled(Exception):
	pass


def baseDir():
	return extraengines.baseDir()


def manifestPath():
	return os.path.join(baseDir(), "phonon.json")


def _read():
	try:
		with open(manifestPath(), encoding="utf-8") as handle:
			data = json.load(handle)
		if not isinstance(data, dict):
			data = {}
	except (OSError, ValueError):
		data = {}
	for name in ("models", "voices"):
		if not isinstance(data.get(name), dict):
			data[name] = {}
	if not isinstance(data.get("runtime"), dict):
		data["runtime"] = {}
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
			log.debugWarning("AF TTS: could not write the Phonon manifest", exc_info=True)


def refreshedPath():
	"""The voice list as Gradium publishes it now, once it has been read; the shipped one until then."""
	return os.path.join(baseDir(), "phonon_voices.json")


def saveCatalogue(voices):
	try:
		os.makedirs(baseDir(), exist_ok=True)
		temporary = refreshedPath() + ".tmp"
		with open(temporary, "w", encoding="utf-8") as handle:
			json.dump({"version": 1, "voices": voices}, handle, ensure_ascii=False)
		os.replace(temporary, refreshedPath())
	except OSError:
		log.debugWarning("AF TTS: could not keep the Phonon voice list", exc_info=True)


def catalogue():
	"""The voices Gradium publishes, as this add-on last read them: [{name, voice_id, language, locale, gender...}]."""
	path = refreshedPath()
	try:
		with open(path, encoding="utf-8") as handle:
			voices = json.load(handle).get("voices")
		if voices:
			return [v for v in voices if isinstance(v, dict) and v.get("name") and v.get("language") in LANGUAGES]
	except (OSError, ValueError, AttributeError):
		pass
	path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "phonon_voices.json")
	try:
		with open(path, encoding="utf-8") as handle:
			data = json.load(handle)
		voices = data.get("voices") if isinstance(data, dict) else data
		return [v for v in voices if isinstance(v, dict) and v.get("name") and v.get("language") in LANGUAGES]
	except (OSError, ValueError):
		log.error("AF TTS: the Phonon voice catalogue could not be read", exc_info=True)
		return []


def packFor(language):
	"""Which download carries a language: the base model, or its own language pack."""
	return "base" if language in BASE_LANGUAGES else language


def _fetch(url, timeout=60, accept="application/json"):
	request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
	with urllib.request.urlopen(request, timeout=timeout) as response:
		return response.read()


def _json(url):
	return json.loads(_fetch(url).decode("utf-8", "replace"))


def runtimeSource():
	"""What to download for the runtime and the base model: the file OnjLouis's latest release names, with its hash."""
	release = _json(RELEASE)
	asset = None
	for item in release.get("assets") or []:
		if item.get("name") == "phonon-update.json":
			asset = item
			break
	if asset is None:
		raise DownloadError("Phonon's publisher lists no runtime today.")
	update = _json(asset.get("browser_download_url"))
	url = str(update.get("url") or "")
	sha256 = str(update.get("sha256") or "")
	if not url.startswith(DOWNLOAD) or not re.fullmatch("[0-9a-f]{64}", sha256):
		raise DownloadError("Phonon's runtime is not where its publisher says it is.")
	return {"url": url, "sha256": sha256, "size": int(update.get("size") or 0), "version": str(update.get("version") or "")}


def packSource(code):
	"""What to download for one language pack, from the list OnjLouis publishes."""
	packs = _json(PACKS)
	entry = packs.get(code)
	if not isinstance(entry, dict):
		raise DownloadError("Phonon has no language pack for that language today.")
	version = str(entry.get("version") or "1")
	sha256 = str(entry.get("sha256") or "")
	if not re.fullmatch("[0-9a-f]{64}", sha256) or not re.fullmatch("[0-9A-Za-z.\\-]+", version):
		raise DownloadError("Phonon's language pack list is not usable today.")
	return {
		"url": "%slanguage-packs-v%s/phonon-%s.zip" % (DOWNLOAD, version, code),
		"sha256": sha256,
		"size": int(entry.get("size") or 0),
		"version": version,
	}


def _download(url, target, expected=None, progress=None, cancel=None, offset=0, totalSize=0):
	request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
	digest = hashlib.sha256()
	done = 0
	with urllib.request.urlopen(request, timeout=60) as response:
		size = int(response.headers.get("Content-Length") or 0) or totalSize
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
					progress(offset + done, offset + size)
	if expected and digest.hexdigest() != expected:
		try:
			os.remove(target)
		except OSError:
			pass
		raise DownloadError("The downloaded file is not the one that was published; nothing was installed.")


def _extract(zipPath, members):
	"""Write the files of a zip where Phonon expects them: (member, destination) pairs, nothing outside the folder."""
	base = baseDir()
	written = []
	with zipfile.ZipFile(zipPath) as archive:
		names = archive.namelist()
		for member, destination in members.items():
			if member.endswith("/"):
				pairs = [(n, destination + n[len(member):]) for n in names if n.startswith(member) and not n.endswith("/")]
			else:
				pairs = [(member, destination)] if member in names else []
			for source, target in pairs:
				parts = [part for part in target.split("/") if part]
				if any(part in ("..", ".") or ":" in part or "\\" in part for part in parts):
					continue
				full = os.path.join(base, *parts)
				os.makedirs(os.path.dirname(full), exist_ok=True)
				with archive.open(source) as reader, open(full + ".part", "wb") as writer:
					while True:
						chunk = reader.read(1 << 20)
						if not chunk:
							break
						writer.write(chunk)
				os.replace(full + ".part", full)
				written.append("/".join(parts))
	return written


def _languages(folder):
	try:
		with open(os.path.join(baseDir(), *folder.split("/"), "config.json"), encoding="utf-8") as handle:
			return [str(item) for item in json.load(handle).get("languages", [])]
	except (OSError, ValueError):
		return []


def _runtimeReady(data=None):
	data = data if data is not None else _read()
	runtime = data.get("runtime") or {}
	files = runtime.get("files") or []
	return bool(files) and all(os.path.isfile(os.path.join(baseDir(), *name.split("/"))) for name in files)


def _modelReady(code, data=None):
	data = data if data is not None else _read()
	entry = data["models"].get(code) or {}
	folder = entry.get("dir") or ("models/" + code)
	root = os.path.join(baseDir(), *folder.split("/"))
	for name in ("config.json", "tokenizer.json"):
		if not os.path.isfile(os.path.join(root, name)):
			return False
	return any(os.path.isfile(os.path.join(root, name)) for name in ("model.safetensors", "model.q8.gguf"))


def _rememberVoices(data, code):
	"""Keep Gradium's own words about each voice, so the add-on shows its language and description."""
	entry = data["models"].get(code) or {}
	languages = entry.get("languages") or [code]
	for voice in catalogue():
		if voice.get("language") in languages or packFor(voice.get("language")) == code:
			data["voices"][voice["name"]] = {
				key: voice.get(key) for key in ("language", "locale", "gender", "age", "description")
			}


def ensureRuntime(progress=None, cancel=None):
	"""The runtime and the base model, which every Phonon voice needs."""
	data = _read()
	if _runtimeReady(data):
		return
	source = runtimeSource()
	target = os.path.join(baseDir(), "phonon-runtime.zip")
	os.makedirs(baseDir(), exist_ok=True)
	_download(source["url"], target, source["sha256"], progress=progress, cancel=cancel, totalSize=source["size"])
	written = _extract(target, {
		"synthDrivers/phononLocal/bin/ptts_ffi.dll": "bin/ptts_ffi.dll",
		"synthDrivers/phononLocal/bin/libunwind.dll": "bin/libunwind.dll",
		"data/phonon/": "models/base/",
		"doc/en/Licenses/": "licenses/",
	})
	try:
		os.remove(target)
	except OSError:
		pass
	if "bin/ptts_ffi.dll" not in written:
		raise DownloadError("The Phonon download held no runtime.")
	data = _read()
	data["runtime"] = {
		"files": ["bin/ptts_ffi.dll", "bin/libunwind.dll"],
		"library": "bin/ptts_ffi.dll",
		"version": source["version"],
		"sha256": source["sha256"],
	}
	data["models"]["base"] = {
		"dir": "models/base",
		"languages": _languages("models/base") or list(BASE_LANGUAGES),
		"version": source["version"],
		"sha256": source["sha256"],
	}
	_rememberVoices(data, "base")
	_write(data)
	log.info("AF TTS: installed the Phonon runtime and base voices")


def ensurePack(code, progress=None, cancel=None):
	if code == "base":
		ensureRuntime(progress=progress, cancel=cancel)
		return
	data = _read()
	if _modelReady(code, data):
		return
	source = packSource(code)
	target = os.path.join(baseDir(), "phonon-%s.zip" % code)
	os.makedirs(baseDir(), exist_ok=True)
	_download(source["url"], target, source["sha256"], progress=progress, cancel=cancel, totalSize=source["size"])
	# every file of a language pack goes to its own folder
	with zipfile.ZipFile(target) as archive:
		written = _extract(target, {name: "models/%s/%s" % (code, name) for name in archive.namelist() if not name.endswith("/")})
	try:
		os.remove(target)
	except OSError:
		pass
	if not written:
		raise DownloadError("The Phonon language pack was empty.")
	data = _read()
	data["models"][code] = {
		"dir": "models/%s" % code,
		"languages": _languages("models/%s" % code) or [code],
		"version": source["version"],
		"sha256": source["sha256"],
	}
	_rememberVoices(data, code)
	_write(data)
	log.info("AF TTS: installed the Phonon language pack %s" % code)


def _mark(voice):
	directory = os.path.join(baseDir(), "installed")
	try:
		os.makedirs(directory, exist_ok=True)
		with open(os.path.join(directory, voice.key), "w", encoding="utf-8") as handle:
			handle.write(voice.engineId)
	except OSError:
		log.debugWarning("AF TTS: could not mark the Phonon voice %s" % voice.key, exc_info=True)


def _unmark(voice):
	try:
		os.remove(os.path.join(baseDir(), "installed", voice.key))
	except OSError:
		pass


def _marked():
	try:
		return set(os.listdir(os.path.join(baseDir(), "installed")))
	except OSError:
		return set()


def hasVoice(voice):
	code = voice.engineId.split(":")[1]
	return voice.key in _marked() and _runtimeReady() and _modelReady(code)


def install(voice, progress=None, cancel=None):
	code = voice.engineId.split(":")[1]
	if hasVoice(voice):
		return
	try:
		ensureRuntime(progress=progress, cancel=cancel)
		ensurePack(code, progress=progress, cancel=cancel)
	except Cancelled:
		raise
	except DownloadError:
		raise
	except Exception as error:
		raise DownloadError("The voice could not be downloaded: %s" % (error,))
	_mark(voice)


def remove(voice):
	"""Remove one voice. Its model and the runtime stay while another voice still needs them."""
	_unmark(voice)
	code = voice.engineId.split(":")[1]
	remaining = [name for name in _marked() if name.startswith("ph-%s-" % code)]
	if remaining:
		return
	data = _read()
	if code != "base":
		data["models"].pop(code, None)
	_write(data)
	if code != "base":
		folder = os.path.join(baseDir(), "models", code)
		for root, folders, files in os.walk(folder, topdown=False):
			for name in files:
				try:
					os.remove(os.path.join(root, name))
				except OSError:
					pass
			for name in folders:
				try:
					os.rmdir(os.path.join(root, name))
				except OSError:
					pass
		try:
			os.rmdir(folder)
		except OSError:
			pass
	log.info("AF TTS: removed the Phonon voices of %s" % code)


def size(voice):
	code = voice.engineId.split(":")[1]
	folder = os.path.join(baseDir(), "models", code)
	total = 0
	for root, _folders, files in os.walk(folder):
		for name in files:
			try:
				total += os.path.getsize(os.path.join(root, name))
			except OSError:
				pass
	return total


def rows(voices=None):
	"""One row per Phonon voice: Gradium's own description, and the language pack it needs."""
	out = []
	for voice in (voices if voices is not None else catalogue()):
		language = voice.get("language")
		code = packFor(language)
		name = voice.get("name") or "?"
		gender = (voice.get("gender") or "").lower()
		label = "Phonon: %s" % name
		if gender:
			label += " (%s)" % gender
		if voice.get("locale"):
			label += ", %s" % voice["locale"]
		note = (voice.get("description") or "").strip()
		note = (note + " " if note else "") + (
			_("Gradium's Phonon model, %s. Not part of the add-on: downloaded from its publishers, "
			  "attribution to Gradium required, commercial use not allowed.") % LICENCE
		)
		out.append({
			"key": "ph-%s-%s" % (code, name),
			"archive": "ph-%s-%s.zip" % (code, name),
			"name": label,
			"lang": language,
			"engineId": "phonon:%s:%s" % (code, name),
			"mb": 105 if code != "base" else 130,
			"note": note,
			"license": LICENCE,
		})
	return out
