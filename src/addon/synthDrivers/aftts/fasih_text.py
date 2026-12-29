# AF TTS for NVDA - Fasih's pronunciation rules in front of the Fasih voices.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# Fasih reads Arabic with a set of its own rules: a default dictionary of words,
# letters, symbols, currencies and abbreviations, an emoji table, and any rules
# the user adds. They are applied to the text before RHVoice sees it, so the
# Fasih voices pronounce words the way Fasih does. Every failure falls back to
# the text as it came, so speech never stops.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

import os
import threading

from logHandler import log

from . import paths

_lock = threading.RLock()
_ready = None
_error = None


def _manager():
	global _ready, _error
	if _ready is not None:
		return _ready
	with _lock:
		if _ready is not None:
			return _ready
		try:
			from .vendor.fasih.pbt import dictionary_manager as manager

			manager.load_default()
			try:
				manager.load_user_dictionary(os.path.join(paths.dataDir(), "fasih"))
			except Exception:
				log.debugWarning("AF TTS: the user pronunciation rules could not be read", exc_info=True)
			_ready = manager
			log.info("AF TTS: Fasih pronunciation rules are ready")
		except Exception as error:
			_error = str(error)
			log.warning("AF TTS: Fasih pronunciation rules are not available", exc_info=True)
			_ready = False
	return _ready


def available():
	return bool(_manager())


def prepare(text, lang=None):
	"""Apply Fasih's rules to a piece of text: the Arabic rules for Arabic, the English front end for English."""
	if not text:
		return text
	root = (lang or "").split("_")[0].lower()
	if root == "en":
		return _prepareEnglish(text)
	if root and root != "ar":
		return text
	manager = _manager()
	if not manager:
		return text
	try:
		with _lock:
			prepared = text
			try:
				from .vendor.fasih.arabic import ar_textnorm

				options = dict(getattr(ar_textnorm, "DEFAULTS", {}) or {})
				prepared = ar_textnorm.normalize(prepared, options) or prepared
			except Exception:
				log.debugWarning("AF TTS: Arabic numbers and dates could not be read out", exc_info=True)
			try:
				prepared = manager.replace_emojis(prepared)
			except Exception:
				prepared = text
			try:
				prepared = manager.apply_default_rules(prepared)
			except Exception:
				log.debugWarning("AF TTS: the default pronunciation rules failed on this text", exc_info=True)
			try:
				prepared = manager.apply_user_dictionary(prepared)
			except Exception:
				pass
			try:
				from .vendor.fasih.arabic import ar_prep

				# Fasih's own order: everyday case endings, then the pausal form at the end of a phrase,
				# then the connected-speech hamzat al-wasl, which only the neighbouring word can decide.
				prepared = ar_prep.light_case(prepared)
				prepared = ar_prep.pausal_ending(prepared)
				prepared = ar_prep.mark_wasl(prepared)
			except Exception:
				log.debugWarning("AF TTS: the connected-speech preparation failed", exc_info=True)
			return prepared or text
	except Exception:
		log.debugWarning("AF TTS: Fasih text preparation failed", exc_info=True)
		return text


def _prepareEnglish(text):
	"""Fasih's English front end: money, dates, times, abbreviations, addresses and keyboard keys as words.

	RHVoice's English lexicon reads plain words well but drops the point in decimals and the percent sign,
	so "£12.50" or "Alt+F4" reach a screen reader user wrongly. Everything here is regular expressions and
	falls back to the untouched text, so a failure can never stop speech.
	"""
	try:
		from .vendor.fasih import en_prep

		return en_prep.prepare(text, day_first=False) or text
	except Exception:
		log.debugWarning("AF TTS: the English text front end failed on this text", exc_info=True)
		return text
