# AF TTS for NVDA - the synthesizer driver.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# AF TTS speaks Arabic and English with the voice chosen for each language, and
# it can use any synthesizer NVDA already has, so the voices of other add-ons
# and of Windows can be mixed with its own downloadable voices inside the same
# sentence.

import queue
import threading

import addonHandler
from autoSettingsUtils.driverSetting import DriverSetting, NumericDriverSetting
from autoSettingsUtils.utils import StringParameterInfo
from logHandler import log
from speech.commands import (
	BreakCommand,
	CharacterModeCommand,
	IndexCommand,
	LangChangeCommand,
	PitchCommand,
	RateCommand,
	VolumeCommand,
)
from synthDriverHandler import (
	SynthDriver as SynthDriverBase,
	VoiceInfo,
	synthDoneSpeaking,
	synthIndexReached,
)

from . import audio, barq, extraengines, fasih_loudness, fasih_text, gemini, nvdaengines, rawi, registry, rhvoice, store, textproc

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message


AUTO = "auto"

TASHKEEL_CHOICES = (
	("combined", _("Barq and Rawi together")),
	("barq", _("Barq only")),
	("rawi", _("Rawi only")),
	("basic", _("Built-in rule")),
	("off", _("Off")),
)

PUNCTUATION_LEVELS = (
	("all", _("All marks")),
	("some", _("Sentence ends only")),
	("none", _("No punctuation")),
)

EMOJI_CHOICES = (
	("auto", _("Leave as they are")),
	("names", _("Say the emoji name")),
)

PUNCTUATION_CHOICES = (
	("auto", _("Leave as they are")),
	("names", _("Say the punctuation name")),
	("none", _("Drop punctuation")),
)

NUMBERS_CHOICES = (
	("auto", _("Leave as digits")),
	("words", _("Say numbers as words")),
	("digits", _("Say every digit on its own")),
)


def _choices(pairs):
	from collections import OrderedDict

	out = OrderedDict()
	for value, label in pairs:
		out[value] = StringParameterInfo(value, label)
	return out


class SynthDriver(SynthDriverBase):
	name = "aftts"
	description = _("AF TTS")
	_configSection = "speech"
	supportedCommands = {IndexCommand, LangChangeCommand, BreakCommand, CharacterModeCommand}
	supportedNotifications = frozenset({synthIndexReached, synthDoneSpeaking})
	supportedSettings = (
		DriverSetting(
			"arabicEngine",
			_("Arabic &engine"),
			availableInSettingsRing=True,
			defaultVal=AUTO,
		),
		DriverSetting(
			"arabicVoice",
			_("Arabic &voice"),
			availableInSettingsRing=True,
			defaultVal=AUTO,
		),
		DriverSetting(
			"englishEngine",
			_("English e&ngine"),
			availableInSettingsRing=True,
			defaultVal=AUTO,
		),
		DriverSetting(
			"englishVoice",
			_("English &voice"),
			availableInSettingsRing=True,
			defaultVal=AUTO,
		),
		DriverSetting(
			"voice",
			_("&Other languages"),
			availableInSettingsRing=True,
			defaultVal=AUTO,
		),
		NumericDriverSetting("rate", _("&Rate"), availableInSettingsRing=True, defaultVal=50),
		NumericDriverSetting("pitch", _("&Pitch"), availableInSettingsRing=True, defaultVal=50),
		NumericDriverSetting("volume", _("&Volume"), availableInSettingsRing=True, defaultVal=100),
		DriverSetting("tashkeel", _("Arabic &vowel marks"), defaultVal="combined"),
		DriverSetting("emoji", _("&Emoji"), defaultVal="auto"),
		DriverSetting("punctuation", _("&Punctuation"), defaultVal="auto"),
		DriverSetting("punctLevel", _("Punctuation &level"), defaultVal="all"),
		DriverSetting("numbers", _("&Numbers"), defaultVal="auto"),
	)

	def __init__(self):
		self._registry = registry.Registry()
		self._speaker = audio.Speaker()
		self._lock = threading.RLock()
		self._queue = queue.Queue()
		self._worker = None
		self._token = 0
		self._pending = 0
		self._currentSub = None
		self._subEvent = threading.Event()
		self._voice = AUTO
		self._arabicEngine = AUTO
		self._arabicVoice = AUTO
		self._englishEngine = AUTO
		self._englishVoice = AUTO
		self._rate = 50
		self._pitch = 50
		self._volume = 100
		self._tashkeel = "combined"
		self._emoji = "auto"
		self._punctuation = "auto"
		self._punctLevel = "all"
		self._numbers = "auto"
		self._language = ""
		try:
			synthDoneSpeaking.register(self._onSubDone)
			synthIndexReached.register(self._onSubIndex)
		except Exception:
			log.debugWarning("AF TTS: could not watch the other synthesizers", exc_info=True)
		super().__init__()
		log.info("AF TTS: ready with %d voices" % len(self._registry.targets()))

	# ------------------------------------------------------------ voices

	def _get_availableVoices(self):
		from collections import OrderedDict

		out = OrderedDict()
		out[AUTO] = VoiceInfo(AUTO, _("Automatic (best voice for each language)"), None)
		try:
			out.update(self._registry.voiceInfos())
		except Exception:
			log.exception("AF TTS: could not build the voice list")
		if len(out) <= 1:
			# Last resort: eSpeak always ships with NVDA.
			try:
				for vid, vinfo in nvdaengines.voicesOf("espeak"):
					out["v:espeak:%s" % vid] = VoiceInfo(
						"v:espeak:%s" % vid, vinfo.displayName, getattr(vinfo, "language", None)
					)
			except Exception:
				pass
		return out

	def _get_voice(self):
		available = self.availableVoices
		if self._voice in available:
			return self._voice
		return AUTO

	def _set_voice(self, value):
		self._voice = value or AUTO

	def _get_language(self):
		target = self._registry.resolve(self._voice)
		if target is not None and target.language:
			return target.language
		return None

	def _get_availableLanguages(self):
		return {info.language for info in self.availableVoices.values() if info.language}

	def _languageChoices(self, root, label):
		from collections import OrderedDict

		out = OrderedDict()
		out[AUTO] = VoiceInfo(AUTO, label, None)
		try:
			for key, target in self._registry.byRoot(root).items():
				out[key] = VoiceInfo(key, target.displayName, target.language)
		except Exception:
			log.exception("AF TTS: could not list the %s voices" % root)
		return out

	# NVDA looks these up as "available{setting.id.capitalize()}s", and
	# capitalize() lowercases the rest, so the names below are what it asks for.
	def _engineChoices(self, root, label):
		from collections import OrderedDict

		out = OrderedDict()
		out[AUTO] = VoiceInfo(AUTO, label, None)
		try:
			for key, name in self._registry.enginesFor(root).items():
				out[key] = VoiceInfo(key, name, None)
		except Exception:
			log.exception("AF TTS: could not list the %s engines" % root)
		return out

	@property
	def availableArabicengines(self):
		return self._engineChoices("ar", _("Automatic (best Arabic engine)"))

	availableArabicEngines = availableArabicengines

	def _get_arabicEngine(self):
		return self._arabicEngine

	def _set_arabicEngine(self, value):
		self._arabicEngine = value or AUTO

	@property
	def availableEnglishengines(self):
		return self._engineChoices("en", _("Automatic (best English engine)"))

	availableEnglishEngines = availableEnglishengines

	def _get_englishEngine(self):
		return self._englishEngine

	def _set_englishEngine(self, value):
		self._englishEngine = value or AUTO

	@property
	def availableArabicvoices(self):
		return self._voicesOfChosenEngine("ar", self._arabicEngine, _("Automatic (first voice of this engine)"))

	availableArabicVoices = availableArabicvoices

	def _voicesOfChosenEngine(self, root, engineKey, autoLabel):
		from collections import OrderedDict

		out = OrderedDict()
		out[AUTO] = VoiceInfo(AUTO, autoLabel, None)
		try:
			if engineKey and engineKey != AUTO:
				voices = self._registry.voicesOfEngine(root, engineKey)
			else:
				voices = self._registry.byRoot(root)
			for key, target in voices.items():
				out[key] = VoiceInfo(key, target.displayName, target.language)
		except Exception:
			log.exception("AF TTS: could not list the %s voices" % root)
		return out

	def _get_arabicVoice(self):
		return self._arabicVoice

	def _set_arabicVoice(self, value):
		self._arabicVoice = value or AUTO

	@property
	def availableEnglishvoices(self):
		return self._voicesOfChosenEngine("en", self._englishEngine, _("Automatic (first voice of this engine)"))

	availableEnglishVoices = availableEnglishvoices

	def _get_englishVoice(self):
		return self._englishVoice

	def _set_englishVoice(self, value):
		self._englishVoice = value or AUTO

	# ------------------------------------------------------------ simple settings

	def _get_rate(self):
		return self._rate

	def _set_rate(self, value):
		self._rate = int(value)

	def _get_pitch(self):
		return self._pitch

	def _set_pitch(self, value):
		self._pitch = int(value)

	def _get_volume(self):
		return self._volume

	def _set_volume(self, value):
		self._volume = int(value)

	@property
	def availableTashkeels(self):
		return _choices(TASHKEEL_CHOICES)

	def _get_tashkeel(self):
		return self._tashkeel

	def _set_tashkeel(self, value):
		self._tashkeel = value or "off"

	@property
	def availableEmojis(self):
		return _choices(EMOJI_CHOICES)

	def _get_emoji(self):
		return self._emoji

	def _set_emoji(self, value):
		self._emoji = value or "auto"

	@property
	def availablePunctuations(self):
		return _choices(PUNCTUATION_CHOICES)

	def _get_punctuation(self):
		return self._punctuation

	def _set_punctuation(self, value):
		self._punctuation = value or "auto"

	@property
	def availablePunctlevels(self):
		return _choices(PUNCTUATION_LEVELS)

	availablePunctLevels = availablePunctlevels

	def _get_punctLevel(self):
		return self._punctLevel

	def _set_punctLevel(self, value):
		self._punctLevel = value or "all"

	@property
	def availableNumbers(self):
		return _choices(NUMBERS_CHOICES)

	# NVDA appends an "s" to the setting id, so the id "numbers" is asked for as
	# "availableNumberss".
	availableNumberss = availableNumbers

	def _get_numbers(self):
		return self._numbers

	def _set_numbers(self, value):
		self._numbers = value or "auto"

	# ------------------------------------------------------------ speech

	def _voiceKeyFor(self, lang):
		root = (lang or "").split("_")[0].lower()
		targets = self._registry.targets()
		if root in ("ar", "en"):
			if root == "ar":
				engine, chosen = self._arabicEngine, self._arabicVoice
			else:
				engine, chosen = self._englishEngine, self._englishVoice
			# The voice the user picked wins, as long as it belongs to the engine they picked.
			if chosen and chosen != AUTO and chosen in targets:
				if engine in (AUTO, "", None) or targets[chosen].engineKey == engine:
					return chosen
			if engine and engine != AUTO:
				for key, target in self._registry.voicesOfEngine(root, engine).items():
					return key
			target = self._registry.firstFor(root)
			if target is not None:
				return target.key
		else:
			if self._voice and self._voice != AUTO and self._voice in targets:
				return self._voice
		target = targets.get(self._voice)
		if target is not None:
			return target.key
		target = self._registry.first()
		return target.key if target is not None else ""

	def _buildSegments(self, speechSequence):
		segments = []
		current = None
		lang = None

		def start(voiceKey):
			nonlocal current
			current = {"voiceKey": voiceKey, "items": []}
			segments.append(current)

		for item in speechSequence:
			if isinstance(item, str):
				if not item:
					continue
				for runLang, runText in textproc.splitByScript(item, lang):
					key = self._voiceKeyFor(runLang if runLang in ("ar", "en") else lang)
					if current is None or current["voiceKey"] != key:
						start(key)
					try:
						prepared = textproc.prepare(runText, runLang, self)
					except Exception:
						log.debugWarning("AF TTS: text preparation failed", exc_info=True)
						prepared = runText
					if prepared:
						current["items"].append(prepared)
			elif isinstance(item, LangChangeCommand):
				lang = item.lang
			elif isinstance(item, IndexCommand):
				if current is None:
					start(self._voiceKeyFor(lang))
				current["items"].append(item)
			elif isinstance(item, BreakCommand):
				if current is None:
					start(self._voiceKeyFor(lang))
				current["items"].append(item)
			elif isinstance(item, CharacterModeCommand):
				continue
			elif isinstance(item, (PitchCommand, RateCommand, VolumeCommand)):
				continue
			else:
				continue
		return [segment for segment in segments if segment["items"]]

	def speak(self, speechSequence):
		try:
			segments = self._buildSegments(speechSequence)
		except Exception:
			log.exception("AF TTS: could not prepare this speech")
			segments = []
		with self._lock:
			self._token += 1
			token = self._token
			self._drainQueue()
			self._pending = max(1, len(segments))
			for segment in segments:
				segment["token"] = token
				self._queue.put(segment)
			if not segments:
				self._queue.put({"token": token, "empty": True})
			self._startWorker()

	def _drainQueue(self):
		while True:
			try:
				self._queue.get_nowait()
			except queue.Empty:
				return

	def _startWorker(self):
		if self._worker is not None and self._worker.is_alive():
			return
		self._worker = threading.Thread(target=self._run, name="AF TTS speech", daemon=True)
		self._worker.start()

	def _run(self):
		while True:
			segment = self._queue.get()
			if segment is None:
				return
			if segment.get("token") != self._token:
				continue
			if not segment.get("empty"):
				try:
					self._playSegment(segment)
				except Exception:
					log.exception("AF TTS: could not speak this part")
			fire = False
			with self._lock:
				if segment.get("token") == self._token:
					self._pending -= 1
					if self._pending <= 0:
						self._pending = 0
						fire = True
			if fire:
				try:
					synthDoneSpeaking.notify(synth=self)
				except Exception:
					log.debugWarning("AF TTS: could not report the end of speech", exc_info=True)

	def _playSegment(self, segment):
		target = self._registry.resolve(segment.get("voiceKey"))
		if target is None:
			return
		if target.kind == "neural":
			self._playNeural(target, segment["items"])
		elif target.kind == "gemini":
			self._playGemini(target, segment["items"])
		elif target.kind == "rhvoice":
			self._playRhvoice(target, segment["items"])
		elif target.kind in extraengines.KINDS:
			self._playExtra(target, segment["items"])
		else:
			self._playOtherSynth(target, segment["items"])

	def _pieces(self, items):
		"""Cut a segment where index commands and pauses fall."""
		pieces = []
		text = []
		index = None
		for item in items:
			if isinstance(item, str):
				text.append(item)
			elif isinstance(item, IndexCommand):
				pieces.append(("".join(text), index, 0))
				text = []
				index = item.index
			elif isinstance(item, BreakCommand):
				pieces.append(("".join(text), index, item.time))
				text = []
				index = None
		pieces.append(("".join(text), index, 0))
		return pieces

	def _playNeural(self, target, items):
		played = False
		for text, index, pause in self._pieces(items):
			if index is not None:
				try:
					synthIndexReached.notify(synth=self, index=index)
				except Exception:
					pass
			if not text.strip():
				continue
			samples, rate = self._registry.neural.synth(
				target.voice,
				text,
				self._rate,
				target.voice.speaker if getattr(target.voice, "speaker", None) is not None else store.getSpeaker(target.key),
			)
			if not samples:
				continue
			if pause:
				self._speaker.playSilence(rate, pause)
			self._speaker.play(samples, rate, volume=self._volume)
			played = True
		if played:
			self._speaker.sync()

	def _playGemini(self, target, items):
		played = False
		for text, index, pause in self._pieces(items):
			if index is not None:
				try:
					synthIndexReached.notify(synth=self, index=index)
				except Exception:
					pass
			if not text.strip():
				continue
			pcm, rate = gemini.synth(text, target.voiceId, self._rate)
			if pause:
				self._speaker.playSilence(rate, pause)
			self._speaker.playPcm16(pcm, rate, volume=self._volume)
			played = True
		if played:
			self._speaker.sync()

	def _playExtra(self, target, items):
		"""A voice of TinyVoca, Phonon or Cadence Pulse: its own engine makes the sound, in its own process."""
		played = False
		for text, index, pause in self._pieces(items):
			if index is not None:
				try:
					synthIndexReached.notify(synth=self, index=index)
				except Exception:
					pass
			if not text.strip():
				continue
			try:
				pcm, rate = extraengines.synth(
					target.kind,
					target.voice.engineId,
					text,
					self._rate,
					self._pitch,
					self._volume,
				)
			except Exception:
				log.debugWarning("AF TTS: %s could not speak this part" % target.kind, exc_info=True)
				# Never leave him in silence: another voice of the same language takes over.
				fallback = self._registry.firstFor(target.language)
				if fallback is not None and fallback.key != target.key:
					self._playSegment({"voiceKey": fallback.key, "items": [text]})
				continue
			if not pcm:
				continue
			if pause:
				self._speaker.playSilence(rate, pause)
			self._speaker.playPcm16(pcm, rate, volume=self._volume)
			played = True
		if played:
			self._speaker.sync()

	def _playRhvoice(self, target, items):
		played = False
		lastRate = 24000
		# Fasih's own output stage: high-pass, make-up gain and a limiter, so its voices sound as they do there.
		try:
			limiter = fasih_loudness.Output(6.0, keep=48)
			limiter.trim_next = True
		except Exception:
			log.debugWarning("AF TTS: the Fasih output stage could not start", exc_info=True)
			limiter = None
		for text, index, pause in self._pieces(items):
			if index is not None:
				try:
					synthIndexReached.notify(synth=self, index=index)
				except Exception:
					pass
			if not text.strip():
				continue
			try:
				preparedText = fasih_text.prepare(text, target.language)
				sound, rate = rhvoice.synth(target.voiceId, preparedText, self._rate, self._pitch)
			except Exception:
				log.debugWarning("AF TTS: RHVoice could not speak this part", exc_info=True)
				# Never leave him in silence: speak the rest with another voice of the same language.
				fallback = self._registry.firstFor(target.language)
				if fallback is not None and fallback.kind != "rhvoice":
					self._playSegment({"voiceKey": fallback.key, "items": [text]})
				continue
			lastRate = rate
			if limiter is not None and sound:
				try:
					sound = limiter.process(sound)
				except Exception:
					log.debugWarning("AF TTS: the Fasih output stage failed", exc_info=True)
					limiter = None
			if pause:
				self._speaker.playSilence(rate, pause)
			if sound:
				self._speaker.playPcm16(sound, rate, volume=self._volume)
				played = True
		if limiter is not None:
			try:
				tail = limiter.flush()
			except Exception:
				tail = b""
			if tail:
				self._speaker.playPcm16(tail, lastRate, volume=self._volume)
		if played:
			self._speaker.sync()

	def _playOtherSynth(self, target, items):
		driver = nvdaengines.instance(target.synth)
		if driver is None:
			return
		try:
			if target.voiceId:
				driver.voice = target.voiceId
		except Exception:
			log.debugWarning("AF TTS: could not set the voice on %s" % target.synth, exc_info=True)
		for setting, value in (("rate", self._rate), ("pitch", self._pitch), ("volume", self._volume)):
			try:
				if driver.isSupported(setting):
					setattr(driver, setting, value)
			except Exception:
				pass
		self._subEvent.clear()
		self._currentSub = driver
		try:
			driver.speak(items)
		except Exception:
			log.exception("AF TTS: %s could not speak" % target.synth)
			self._currentSub = None
			return
		text = "".join(item for item in items if isinstance(item, str))
		timeout = 5.0 + 0.12 * len(text)
		if not self._subEvent.wait(timeout):
			log.debugWarning("AF TTS: %s did not say it had finished" % target.synth)
		self._currentSub = None

	def _onSubDone(self, synth=None):
		if synth is not None and synth is self._currentSub:
			self._subEvent.set()

	def _onSubIndex(self, synth=None, index=None):
		if synth is not None and synth is self._currentSub and index is not None:
			try:
				synthIndexReached.notify(synth=self, index=index)
			except Exception:
				pass

	def cancel(self):
		with self._lock:
			self._token += 1
			self._pending = 0
			self._drainQueue()
		sub = self._currentSub
		self._currentSub = None
		if sub is not None:
			try:
				sub.cancel()
			except Exception:
				pass
		self._speaker.stop()

	def pause(self, switch):
		sub = self._currentSub
		if sub is not None:
			try:
				sub.pause(switch)
				return
			except Exception:
				pass
		player = getattr(self._speaker, "_player", None)
		if player is not None:
			try:
				player.pause(switch)
			except Exception:
				pass

	def terminate(self):
		self.cancel()
		try:
			synthDoneSpeaking.unregister(self._onSubDone)
			synthIndexReached.unregister(self._onSubIndex)
		except Exception:
			pass
		self._queue.put(None)
		self._speaker.close()
		barq.shutdown()
		rawi.shutdown()
		rhvoice.shutdown()
		super().terminate()
