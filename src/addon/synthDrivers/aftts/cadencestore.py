# AF TTS for NVDA - the Cadence Pulse voices: Zakaria Belhadi's engine, downloaded from his own repository.
# Nothing of it is packed here. Its licence (Cadence Pulse Software License Agreement 1.0) allows the engine to be
# used as a component with attribution, which NOTICE.txt and every voice row carry; the files stay at the author's
# address, each checked against the SHA-256 the engine module pins.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

import hashlib
import os
import threading
import urllib.request

from logHandler import log

from . import extraengines

USER_AGENT = "AFTTS-NVDA/1.0 (+https://github.com/Abofareed25)"
LANGUAGES = ("ar", "en")
LICENCE = "Cadence Pulse Software License Agreement 1.0 (proprietary, used with attribution)"
_lock = threading.Lock()


class DownloadError(Exception):
	pass


class Cancelled(Exception):
	pass


def module():
	from .vendor.tinyvoca import cadence

	return cadence


def baseDir():
	"""The same folder the engine is given, so what is installed here is what it loads."""
	return extraengines.cadenceDir()


def _download(url, target, expected, progress=None, cancel=None, offset=0, total=0):
	request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
	digest = hashlib.sha256()
	done = 0
	os.makedirs(os.path.dirname(target), exist_ok=True)
	with urllib.request.urlopen(request, timeout=60) as response:
		size = int(response.headers.get("Content-Length") or 0) or total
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
	if digest.hexdigest() != expected:
		try:
			os.remove(target)
		except OSError:
			pass
		raise DownloadError("A Cadence Pulse file is not the one its author published; nothing was installed.")


def _installEntry(kind, key, progress=None, cancel=None):
	"""One catalogue entry: its files, each checked, then its record in the manifest."""
	cad = module()
	entry = cad.entry_for(kind, key)
	if entry is None:
		raise DownloadError("That Cadence Pulse part is not in the catalogue.")
	base = baseDir()
	total = sum(1 for _u, _s, _d in entry[3])
	for index, (url, sha256, destination) in enumerate(entry[3]):
		target = os.path.join(base, *destination.split("/"))
		os.makedirs(os.path.dirname(target), exist_ok=True)
		if os.path.isfile(target):
			continue
		_download(url, target, sha256, progress=progress, cancel=cancel, offset=index, total=total)
	manifest = cad.read_manifest(base)
	record = cad.manifest_entry(entry)
	if kind == "engine":
		manifest["engine"] = record
	else:
		manifest["voices"][key] = record
	cad.write_manifest(base, manifest)
	log.info("AF TTS: installed the Cadence Pulse %s %s" % (kind, key))


def _present(kind, key):
	cad = module()
	entry = cad.entry_for(kind, key)
	if entry is None:
		return False
	base = baseDir()
	for _url, _sha, destination in entry[3]:
		if destination.endswith(".txt"):
			continue
		if not os.path.isfile(os.path.join(base, *destination.split("/"))):
			return False
	return True


def _mark(voice):
	directory = os.path.join(baseDir(), "installed")
	try:
		os.makedirs(directory, exist_ok=True)
		with open(os.path.join(directory, voice.key), "w", encoding="utf-8") as handle:
			handle.write(voice.engineId)
	except OSError:
		log.debugWarning("AF TTS: could not mark the Cadence voice %s" % voice.key, exc_info=True)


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
	language = voice.engineId.split(":")[1]
	return voice.key in _marked() and _present("engine", "engine") and _present("voices", language)


def install(voice, progress=None, cancel=None):
	language = voice.engineId.split(":")[1]
	if hasVoice(voice):
		return
	try:
		_installEntry("engine", "engine", progress=progress, cancel=cancel)
		_installEntry("voices", language, progress=progress, cancel=cancel)
	except Cancelled:
		raise
	except DownloadError:
		raise
	except Exception as error:
		raise DownloadError("The voice could not be downloaded: %s" % (error,))
	_mark(voice)


def remove(voice):
	"""Remove one voice. Its language's file and the engine stay while another voice still needs them."""
	_unmark(voice)
	language = voice.engineId.split(":")[1]
	remaining = [name for name in _marked() if name.startswith("cd-%s-" % language)]
	if remaining:
		return
	cad = module()
	manifest = cad.read_manifest(baseDir())
	manifest["voices"].pop(language, None)
	cad.write_manifest(baseDir(), manifest)
	log.info("AF TTS: removed the Cadence Pulse %s voices" % language)


def size(voice):
	language = voice.engineId.split(":")[1]
	cad = module()
	total = 0
	for kind, key in (("engine", "engine"), ("voices", language)):
		entry = cad.entry_for(kind, key)
		if entry is None:
			continue
		for _url, _sha, destination in entry[3]:
			try:
				total += os.path.getsize(os.path.join(baseDir(), *destination.split("/")))
			except OSError:
				pass
	return total


def rows():
	"""One row per Cadence Pulse voice, named as its author names it."""
	out = []
	cad = module()
	for kind, key, _size, _files, extra in cad.CATALOGUE:
		if kind != "voices" or key not in LANGUAGES:
			continue
		for number, name, gender in extra.get("voices") or []:
			label = "Cadence Pulse: %s (%s)" % (name, gender)
			note = _(
				"Zakaria Belhadi's Cadence Pulse engine, voice %s. Proprietary but free to use, "
				"downloaded from its author with attribution as its licence requires; not part of the add-on."
			) % name
			out.append({
				"key": "cd-%s-%d" % (key, number),
				"name": label,
				"lang": key,
				"engineId": "cadence:%s:%d" % (key, number),
				"mb": 3,
				"note": note,
				"license": LICENCE,
			})
	return out
