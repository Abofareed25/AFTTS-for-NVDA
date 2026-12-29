# AF TTS for NVDA - downloading, installing and removing voices.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

import os
import shutil
import tarfile
import urllib.request
import zipfile

from logHandler import log

from . import catalog, paths, rhvoice

USER_AGENT = "AFTTS-NVDA/1.0 (+https://github.com/Abofareed25)"


class DownloadError(Exception):
	pass


class Cancelled(Exception):
	pass


def voiceDir(voice):
	return os.path.join(paths.voicesDir(), voice.dirName)


def markerPath(voice):
	"""One marker per voice, even when two voices share one model folder."""
	return os.path.join(voiceDir(voice), ".aftts-%s" % voice.key)


PACK_KINDS = ("fasihpack", "rhvoicepack")
# Engines of their own, each with its own way of holding a voice (TinyVoca: one model file per download).
EXTRA_KINDS = ("tinyvoca", "phonon", "cadence")


def _extra(voice):
	"""The module that installs and removes this kind of voice, or None."""
	if voice.kind == "tinyvoca":
		from . import tinyvocastore

		return tinyvocastore
	if voice.kind == "phonon":
		from . import phononstore

		return phononstore
	if voice.kind == "cadence":
		from . import cadencestore

		return cadencestore
	return None


def packMarker(voice):
	"""A voice pack is a folder in his RHVoice voices folder, so its marker lives beside the setting."""
	return os.path.join(paths.dataDir(), "packs", voice.key)


def isInstalled(voice):
	if voice.kind in PACK_KINDS:
		return os.path.isfile(packMarker(voice))
	if voice.kind in EXTRA_KINDS:
		module = _extra(voice)
		return bool(module and module.hasVoice(voice))
	return os.path.isfile(markerPath(voice))


def modelPresent(voice):
	folder = voiceDir(voice)
	if not os.path.isdir(folder):
		return False
	for _root, _dirs, files in os.walk(folder):
		for name in files:
			if name.endswith(".onnx"):
				return True
	return False


def installedVoices():
	return [v for v in catalog.VOICES if isInstalled(v)]


def installedKeys():
	return {v.key for v in installedVoices()}


def exportVoice(voice, targetPath):
	"""Write one downloaded voice to a zip he can keep or move to another computer."""
	folder = voiceDir(voice)
	if not os.path.isdir(folder):
		raise DownloadError(_("That voice is not on this computer."))
	with zipfile.ZipFile(targetPath, "w", zipfile.ZIP_DEFLATED) as archive:
		for root, _dirs, files in os.walk(folder):
			for name in sorted(files):
				if name.startswith(".aftts-"):
					continue
				source = os.path.join(root, name)
				inside = os.path.relpath(source, folder)
				archive.write(source, os.path.join(voice.dirName, inside))
	return targetPath


def exportVoices(voices, targetPath):
	"""Write several downloaded voices into one zip, each in its own folder."""
	written = 0
	with zipfile.ZipFile(targetPath, "w", zipfile.ZIP_DEFLATED) as archive:
		for voice in voices:
			folder = voiceDir(voice)
			if not os.path.isdir(folder):
				continue
			for root, _dirs, files in os.walk(folder):
				for name in sorted(files):
					if name.startswith(".aftts-"):
						continue
					source = os.path.join(root, name)
					inside = os.path.relpath(source, folder)
					archive.write(source, os.path.join(voice.dirName, inside))
			written += 1
	if not written:
		raise DownloadError(_("Those voices are not on this computer."))
	return targetPath


def installedSize(voice):
	"""How much room a voice takes: a model folder, or the pack folder RHVoice keeps for a voice pack."""
	if voice.kind in EXTRA_KINDS:
		module = _extra(voice)
		return module.size(voice) if module else 0
	if getattr(voice, "isPack", False):
		name = voice.dirName
		try:
			with open(packMarker(voice), "r", encoding="utf-8") as f:
				name = f.read().strip() or name
		except OSError:
			pass
		folder = os.path.join(rhvoice.importedDir(), name)
		if not os.path.isdir(folder):
			folder = rhvoice.voiceFolder(name)
		if folder and os.path.isdir(folder):
			return dirSize(folder)
		return 0
	return dirSize(voiceDir(voice))


def dirSize(path):
	total = 0
	for root, _dirs, files in os.walk(path):
		for name in files:
			try:
				total += os.path.getsize(os.path.join(root, name))
			except OSError:
				pass
	return total


def humanSize(mb):
	if mb >= 1024:
		return "%.1f GB" % (mb / 1024.0)
	return "%d MB" % int(mb)


def _download(url, target, progress=None, cancel=None):
	req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
	try:
		with urllib.request.urlopen(req, timeout=60) as response:
			total = int(response.headers.get("Content-Length") or 0)
			done = 0
			with open(target, "wb") as out:
				while True:
					if cancel is not None and cancel.is_set():
						raise Cancelled()
					chunk = response.read(262144)
					if not chunk:
						break
					out.write(chunk)
					done += len(chunk)
					if progress is not None:
						progress(done, total)
	except Cancelled:
		raise
	except Exception as e:
		raise DownloadError(str(e) or e.__class__.__name__)


def ensureShared(name, progress=None, cancel=None):
	"""Make sure a shared file (lexicon, vocoder) is present. Returns its path."""
	if name not in catalog.SHARED:
		return None
	url, filename, _mb = catalog.SHARED[name]
	target = os.path.join(paths.sharedDir(), filename)
	if os.path.isfile(target) and os.path.getsize(target) > 1024:
		return target
	part = target + ".part"
	_download(url, part, progress=progress, cancel=cancel)
	os.replace(part, target)
	return target


def install(voice, progress=None, cancel=None):
	"""Download and install one voice. progress(done, total) is called as bytes arrive."""
	if isInstalled(voice):
		return
	if voice.kind in EXTRA_KINDS:
		module = _extra(voice)
		if module is None:
			raise DownloadError(_("That engine is not available in this version."))
		module.install(voice, progress=progress, cancel=cancel)
		return
	if voice.kind in PACK_KINDS:
		_installPack(voice, progress=progress, cancel=cancel)
		return
	if modelPresent(voice):
		# Another voice already brought this publisher's model; only this voice is marked installed.
		for extra in voice.extra:
			ensureShared(extra, progress=None, cancel=cancel)
		_writeMarker(voiceDir(voice), voice)
		return
	for extra in voice.extra:
		ensureShared(extra, progress=None, cancel=cancel)
	archivePath = os.path.join(paths.tempDir(), voice.archive)
	if os.path.isfile(archivePath) and os.path.getsize(archivePath) < 1024:
		os.remove(archivePath)
	_download(voice.url, archivePath, progress=progress, cancel=cancel)
	if cancel is not None and cancel.is_set():
		raise Cancelled()
	target = voiceDir(voice)
	if os.path.isdir(target):
		shutil.rmtree(target, ignore_errors=True)
	try:
		with tarfile.open(archivePath, "r:bz2") as tar:
			try:
				tar.extractall(paths.voicesDir(), filter="data")
			except TypeError:
				tar.extractall(paths.voicesDir())
	except Exception as e:
		raise DownloadError(_("The downloaded file could not be unpacked: %s") % (e,))
	finally:
		try:
			os.remove(archivePath)
		except OSError:
			pass
	if not os.path.isdir(target):
		# The archive unpacked under a different folder name; find the model we just added.
		found = _findNewFolder(voice)
		if found is None:
			raise DownloadError(_("The voice was unpacked but its folder was not found."))
		target = found
	_writeMarker(target, voice)
	log.info("AF TTS: installed voice %s in %s" % (voice.key, target))


def _installPack(voice, progress=None, cancel=None):
	"""A voice pack: download the publisher's zip and let RHVoice take it from there."""
	archivePath = os.path.join(paths.tempDir(), voice.archive)
	if os.path.isfile(archivePath) and os.path.getsize(archivePath) < 1024:
		os.remove(archivePath)
	_download(voice.url, archivePath, progress=progress, cancel=cancel)
	if cancel is not None and cancel.is_set():
		raise Cancelled()
	name = voice.dirName
	try:
		name = rhvoice.importPack(archivePath) or name
	except Exception as e:
		raise DownloadError(_("The voice could not be installed: %s") % (e,))
	finally:
		try:
			os.remove(archivePath)
		except OSError:
			pass
	try:
		os.makedirs(os.path.dirname(packMarker(voice)), exist_ok=True)
		with open(packMarker(voice), "w", encoding="utf-8") as f:
			# The folder RHVoice made for it, which is what removal needs.
			f.write(name + "\n")
	except OSError:
		pass
	log.info("AF TTS: installed the voice pack %s" % voice.key)


def _findNewFolder(voice):
	base = paths.voicesDir()
	for name in os.listdir(base):
		full = os.path.join(base, name)
		if os.path.isdir(full) and os.path.isfile(os.path.join(full, "tokens.txt") or ""):
			if not any(name.startswith(".aftts-") for name in os.listdir(full)):
				return full
	return None


def _writeMarker(folder, voice):
	try:
		with open(os.path.join(folder, ".aftts-%s" % voice.key), "w", encoding="utf-8") as f:
			f.write(voice.key + "\n")
	except OSError:
		pass


def remove(voice):
	if voice.kind in EXTRA_KINDS:
		module = _extra(voice)
		if module is not None:
			module.remove(voice)
		return
	if voice.kind in PACK_KINDS:
		_marker = packMarker(voice)
		name = voice.dirName
		try:
			with open(_marker, "r", encoding="utf-8") as f:
				name = f.read().strip() or name
		except OSError:
			pass
		try:
			rhvoice.removeVoice(name)
		except Exception:
			log.debugWarning("AF TTS: could not remove the voice pack %s" % name, exc_info=True)
		try:
			os.remove(_marker)
		except OSError:
			pass
		return
	folder = voiceDir(voice)
	marker = markerPath(voice)
	try:
		if os.path.isfile(marker):
			os.remove(marker)
	except OSError:
		pass
	remaining = []
	if os.path.isdir(folder):
		remaining = [name for name in os.listdir(folder) if name.startswith(".aftts-")]
	if os.path.isdir(folder) and not remaining:
		shutil.rmtree(folder, ignore_errors=True)
	log.info("AF TTS: removed voice %s" % voice.key)


def speakerCount(voice):
	return max(1, voice.speakers)


_SETTINGS = None


def _settingsPath():
	return os.path.join(paths.dataDir(), "settings.json")


def _settings():
	global _SETTINGS
	if _SETTINGS is None:
		try:
			import json

			with open(_settingsPath(), "r", encoding="utf-8") as f:
				_SETTINGS = json.load(f)
		except Exception:
			_SETTINGS = {}
	return _SETTINGS


def _saveSettings():
	try:
		import json

		with open(_settingsPath(), "w", encoding="utf-8") as f:
			json.dump(_settings(), f, ensure_ascii=False, indent=1)
	except Exception:
		pass


def getSpeaker(key):
	try:
		return int(_settings().get("speakers", {}).get(key, 0))
	except Exception:
		return 0


def setSpeaker(key, value):
	data = _settings()
	speakers = data.setdefault("speakers", {})
	speakers[key] = int(value)
	_saveSettings()


def getSetting(name, default=None):
	value = _settings().get(name, default)
	return default if value is None else value


def setSetting(name, value):
	data = _settings()
	data[name] = value
	_saveSettings()
