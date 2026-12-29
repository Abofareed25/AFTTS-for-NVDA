# AF TTS for NVDA - keeping the list of voices up to date.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# The voices published by sherpa-onnx are read from its own release page, so a
# voice its authors add later shows up in Download voices without a new version
# of the add-on. The result is kept on disk and used when the network is not
# reachable.

import json
import os
import re
import time
import urllib.request

from logHandler import log

try:
	import addonHandler

	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

from . import catalog, paths

RELEASE_API = "https://api.github.com/repos/k2-fsa/sherpa-onnx/releases/tags/tts-models"
ASSETS_API = "https://api.github.com/repos/k2-fsa/sherpa-onnx/releases/%s/assets?per_page=100&page=%d"
USER_AGENT = "AFTTS-NVDA/1.0"
FASIH_VOICES_URL = "https://github.com/riadassoum/Fasih/releases/download/voices/voices.json"
RHVOICE_PACKAGES_URL = "https://rhvoice.kvark.crazedns.ru/packages-1.18.json"
# The two engines added later keep their lists with their publishers too, so a voice they add shows up here.
PHONON_VOICES_URL = "https://huggingface.co/gradium/phonon-voices/resolve/main/voices.jsonl"
TINYVOCA_CATALOGUE_URL = (
	"https://raw.githubusercontent.com/riadassoum/Fasih/main/addon_src/synthDrivers/fasih/tinyvoca_catalog.json"
)
# The dialect word lists that travel with this add-on; a model asking for another one is left out.
TINYVOCA_DIALECTS = ("", None, "arz", "apc", "ars")
CACHE_HOURS = 24

# This add-on speaks Arabic and English; other languages' voices are not offered.
OUT_OF_SCOPE = {"french", "german", "norwegian", "turkish", "hebrew"}

KIND_PATTERNS = (
	("vits-piper-", "vits"),
	("vits-", "vits"),
	("kokoro-", "kokoro"),
	("kitten-", "kitten"),
	("matcha-", "matcha"),
	("sherpa-onnx-supertonic", "supertonic"),
	("sherpa-onnx-pocket-tts", "pocket"),
	("nabra-", "kokoro"),
)

LANG_PATTERNS = (
	("-ar_", "ar"),
	("-ar-", "ar"),
	("ar_JO", "ar"),
	("mms-ara", "ar"),
	("nabra", "ar"),
	("-en_", "en"),
	("-en-", "en"),
	("mms-eng", "en"),
	("kokoro", "en"),
	("kitten", "en"),
)

SKIP_WORDS = ("zh", "de", "fr", "es", "it", "pt", "ja", "ko", "ru", "tr", "fa", "hi", "vi", "nl", "pl", "uk", "cs", "sv", "da", "fi", "no", "ar_bg", "multi-lang")


def _cachePath():
	return os.path.join(paths.dataDir(), "remote-catalog.json")


def _kindOf(name):
	for prefix, kind in KIND_PATTERNS:
		if name.startswith(prefix):
			return kind
	return None


def _langOf(name):
	for needle, lang in LANG_PATTERNS:
		if needle in name:
			return lang
	return None


def _qualityOf(name):
	lower = name.lower()
	if "-high" in lower or "fp32" in lower:
		return "high"
	if "-low" in lower:
		return "low"
	if "int8" in lower or "fp16" in lower:
		return "medium"
	return "medium"


def _niceName(name):
	base = name.rsplit(".tar.bz2", 1)[0]
	for prefix, _kind in KIND_PATTERNS:
		if base.startswith(prefix):
			base = base[len(prefix):]
			break
	base = re.sub(r"-(int8|fp16|fp32)$", "", base)
	base = re.sub(r"-(low|medium|high)$", "", base)
	words = re.split(r"[-_]", base)
	words = [w for w in words if w and w not in ("tts", "sherpa", "onnx")]
	return " ".join(words).strip().title() or name


def _entriesFrom(assets):
	out = []
	for asset in assets:
		name = asset.get("name") or ""
		if not name.endswith(".tar.bz2"):
			continue
		kind = _kindOf(name)
		if kind is None:
			continue
		lang = _langOf(name)
		if lang is None:
			continue
		lower = name.lower()
		if any(word in lower for word in SKIP_WORDS) and lang == "en" and "-en_" not in lower and "mms-eng" not in lower:
			continue
		key = "auto-" + re.sub(r"[^a-z0-9]+", "-", name.rsplit(".tar.bz2", 1)[0].lower()).strip("-")
		mb = int(round((asset.get("size") or 0) / (1000 * 1000.0)))
		out.append(
			{
				"key": key,
				"name": _niceName(name),
				"lang": lang,
				"kind": kind,
				"archive": name,
				"mb": max(1, mb),
				"quality": _qualityOf(name),
				"speakers": 1,
				"note": "Published by the sherpa-onnx project.",
			}
		)
	return out


def _getJson(url):
	request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
	with urllib.request.urlopen(request, timeout=20) as response:
		return json.load(response)


def _getText(url):
	request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
	with urllib.request.urlopen(request, timeout=20) as response:
		return response.read().decode("utf-8", "replace")


def _phononEntries():
	"""The voices Gradium publishes for Phonon: one row each, with its own description and its licence."""
	from . import phononstore

	voices = []
	for line in _getText(PHONON_VOICES_URL).splitlines():
		line = line.strip()
		if not line:
			continue
		try:
			entry = json.loads(line)
		except ValueError:
			continue
		if isinstance(entry, dict) and entry.get("name"):
			voices.append(entry)
	voices = [voice for voice in voices if voice.get("language") in phononstore.LANGUAGES]
	if not voices:
		raise RuntimeError("Gradium's list held no voice")
	phononstore.saveCatalogue(voices)
	return phononstore.rows(voices)


def _tinyVocaEntries():
	"""The models Fasih's TinyVoca lists: one row per voice of each Arabic and English model."""
	from . import tinyvocastore

	data = _getJson(TINYVOCA_CATALOGUE_URL)
	models = []
	for entry in data.get("models") or []:
		if not isinstance(entry, dict) or not entry.get("voices"):
			continue
		if entry.get("language") not in tinyvocastore.LANGUAGES:
			continue
		if entry.get("dialect") not in TINYVOCA_DIALECTS:
			continue
		models.append(entry)
	if not models:
		raise RuntimeError("Fasih's TinyVoca catalogue held no model")
	tinyvocastore.saveCatalogue(models)
	return tinyvocastore.rows(models)


def _releaseId():
	data = _getJson(RELEASE_API)
	return data.get("id")


def _sherpaEntries():
	"""Every voice the sherpa-onnx project publishes in its tts-models release."""
	releaseId = _releaseId()
	if not releaseId:
		raise RuntimeError("the release was not found")
	assets = []
	for page in range(1, 8):
		try:
			batch = _getJson(ASSETS_API % (releaseId, page))
		except Exception:
			if not assets:
				raise
			break
		if not batch:
			break
		assets.extend(batch)
		if len(batch) < 100:
			break
	return _entriesFrom(assets)


def _fasihEntries():
	"""The voices of the Fasih project: one pack each, compact and premium, Arabic and English.

	Its own release carries the list, so a voice its authors publish later appears here on the next
	refresh without a new version of this add-on. French, German, Norwegian and Turkish are outside
	this add-on's scope and are left out.
	"""
	data = _getJson(FASIH_VOICES_URL)
	out = []
	for voice in data.get("voices") or []:
		try:
			language = (voice.get("language") or "Arabic").strip().lower()
			if language in OUT_OF_SCOPE:
				continue
			address = voice.get("dataUrl") or ""
			if not address:
				continue
			identifier = voice.get("id") or voice.get("name")
			if not identifier:
				continue
			quality = (voice.get("quality") or "compact").strip().lower()
			name = voice.get("name") or identifier
			size = voice.get("size") or 0
			note = (voice.get("description") or "").strip()
			if len(note) > 240:
				note = note[:237].rstrip() + "..."
			out.append(
				{
					"key": "fasih-%s" % identifier
					if str(identifier).lower().endswith("-" + quality)
					else "fasih-%s-%s" % (identifier, quality),
					"name": "%s (%s)" % (name, _("Compact") if quality == "compact" else _("Premium")),
					"lang": "en" if language.startswith("english") else "ar",
					"kind": "fasihpack",
					"archive": address.rsplit("/", 1)[-1] or identifier + ".zip",
					"mb": max(1, int(round(size / 1000000.0))) if size else 20,
					"quality": quality,
					"speakers": 1,
					"note": note or _("A voice of the Fasih project."),
					"url": address,
					"sample": voice.get("sampleUrl"),
				}
			)
		except Exception:
			continue
	return out


def _rhvoiceEntries():
	"""The voices of the RHVoice project, in the languages this add-on speaks.

	Arabic is not in that catalogue; the Fasih voices cover it. Its demo files become the Listen
	button for these rows.
	"""
	data = _getJson(RHVOICE_PACKAGES_URL)
	out = []
	for language in data.get("languages") or []:
		try:
			if (language.get("lang2code") or "") != "en":
				continue
			for voice in language.get("voices") or []:
				address = voice.get("dataUrl") or ""
				name = voice.get("name")
				if not address or not name:
					continue
				identifier = (voice.get("id") or name).lower().replace(" ", "-")
				out.append(
					{
						"key": "rhvoice-%s" % identifier,
						"name": name,
						"lang": "en",
						"kind": "rhvoicepack",
						"archive": address.rsplit("/", 1)[-1] or identifier + ".zip",
						"mb": 5,
						"quality": "standard",
						"speakers": 1,
						"note": _("A voice of the RHVoice project."),
						"url": address,
						"sample": voice.get("demoUrl"),
					}
				)
		except Exception:
			continue
	return out


SOURCES = (
	("sherpa", _sherpaEntries),
	("fasih", _fasihEntries),
	("rhvoice", _rhvoiceEntries),
	("phonon", _phononEntries),
	("tinyvoca", _tinyVocaEntries),
)


def _readCache():
	"""The last answer from each publisher, kept on disk so the list is there without a network."""
	try:
		with open(_cachePath(), "r", encoding="utf-8") as f:
			data = json.load(f)
	except Exception:
		return {"sources": {}}
	if "sources" not in data:
		# An older file held the sherpa-onnx answer alone.
		return {"sources": {"sherpa": {"time": data.get("time") or 0, "entries": data.get("entries") or []}}}
	return data


def _writeCache(data):
	try:
		os.makedirs(os.path.dirname(_cachePath()), exist_ok=True)
		with open(_cachePath(), "w", encoding="utf-8") as f:
			json.dump(data, f, ensure_ascii=False)
	except Exception:
		pass


def _shippedSnapshot():
	"""The list as it stood when this version was built, so the first run has it without a network."""
	try:
		with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "packs.json"), "r", encoding="utf-8") as f:
			return json.load(f).get("sources") or {}
	except Exception:
		return {}


def loadCached():
	data = _readCache()
	sources = dict(data.get("sources") or {})
	shipped = _shippedSnapshot()
	for name in shipped:
		if name not in sources:
			sources[name] = shipped[name]
	for _name, source in sources.items():
		catalog.addRemote((source or {}).get("entries") or [])


def ageHours(name=None):
	"""How long since a source was read; a failed attempt counts, so it is not retried at once."""
	data = _readCache()
	sources = data.get("sources") or {}
	attempts = data.get("attempts") or {}
	if name is None:
		ages = [
			(time.time() - max(float((source or {}).get("time") or 0), float(attempts.get(key) or 0))) / 3600.0
			for key, source in sources.items()
		]
		ages += [(time.time() - float(stamp or 0)) / 3600.0 for stamp in attempts.values()]
		return min(ages) if ages else 1e9
	source = sources.get(name)
	stamp = max(float((source or {}).get("time") or 0), float(attempts.get(name) or 0))
	if not source and not stamp:
		return 1e9
	return (time.time() - stamp) / 3600.0


def updateNow(only=None):
	"""Ask each publisher for its current list. A source that fails keeps the answer it had."""
	data = _readCache()
	sources = data.setdefault("sources", {})
	attempts = data.setdefault("attempts", {})
	total = 0
	for name, fetchOne in SOURCES:
		if only and name not in only:
			continue
		attempts[name] = time.time()
		try:
			entries = fetchOne()
		except Exception:
			log.debugWarning("AF TTS: could not read the %s voice list" % name, exc_info=True)
			continue
		if not entries:
			continue
		sources[name] = {"time": time.time(), "entries": entries}
		catalog.addRemote(entries)
		total += len(entries)
	_writeCache(data)
	return total


_refreshing = False


def maybeUpdateInBackground(onDone=None):
	"""Refresh the online lists that are old, without holding anything up."""
	global _refreshing
	loadCached()
	if _refreshing:
		return
	stale = [name for name, _fetchOne in SOURCES if ageHours(name) >= CACHE_HOURS]
	if not stale:
		return
	import threading

	_refreshing = True

	def worker():
		global _refreshing
		try:
			count = updateNow(only=stale)
			log.info("AF TTS: %d voices read from the publishers' pages" % count)
		except Exception:
			log.debugWarning("AF TTS: could not read the online voice lists", exc_info=True)
			return
		finally:
			_refreshing = False
		if onDone is not None:
			try:
				onDone()
			except Exception:
				pass

	threading.Thread(target=worker, name="AF TTS catalogue", daemon=True).start()
