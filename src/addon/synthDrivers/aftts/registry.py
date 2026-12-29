# AF TTS for NVDA - one list of every voice the add-on can speak with.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

from collections import OrderedDict

from synthDriverHandler import VoiceInfo

from . import catalog, extraengines, gemini, neural, nvdaengines, rhvoice, store

NEURAL = "n:"
NVDA = "v:"


class Target:
	"""One voice, either a downloaded neural voice or a voice of an installed synthesizer."""

	__slots__ = ("key", "kind", "displayName", "language", "voice", "synth", "voiceId")

	def __init__(self, key, kind, displayName, language, voice=None, synth=None, voiceId=None):
		self.key = key
		self.kind = kind
		self.displayName = displayName
		self.language = language or ""
		self.voice = voice
		self.synth = synth
		self.voiceId = voiceId

	@property
	def root(self):
		return (self.language or "").split("_")[0].lower()

	@property
	def engineKey(self):
		if self.kind == "neural":
			return "neural"
		if self.kind == "gemini":
			return "gemini"
		if self.kind == "rhvoice":
			return "rhvoice"
		if self.kind in extraengines.KINDS:
			return self.kind
		return "nvda:" + (self.synth or "")

	@property
	def engineName(self):
		if self.kind == "neural":
			return "AF TTS voices"
		if self.kind == "gemini":
			return "Gemini online"
		if self.kind == "rhvoice":
			return _("Fasih (RHVoice)")
		if self.kind in extraengines.KINDS:
			return extraengines.NAMES.get(self.kind, self.kind)
		for entry in nvdaengines.snapshot():
			try:
				if entry[0] == self.synth:
					return entry[1]
			except (TypeError, IndexError):
				continue
		return self.synth or ""

	@property
	def languages(self):
		return {part.strip().split("_")[0].lower() for part in (self.language or "").split(",") if part.strip()}

	def __repr__(self):
		return "Target(%r)" % (self.key,)


class Registry:
	def __init__(self):
		self.neural = neural.NeuralEngine()
		self._targets = None

	def refresh(self):
		self._targets = None

	def targets(self):
		if self._targets is None:
			self._targets = self._build()
		return self._targets

	def _build(self):
		out = OrderedDict()
		for voice in store.installedVoices():
			if voice.isPack:
				# A Fasih or RHVoice voice pack is spoken by the RHVoice engine and listed below.
				continue
			key = NEURAL + voice.key
			name = "%s (%s, %s)" % (voice.name, voice.engineName, catalog.langName(voice.lang))
			kind = voice.kind if voice.kind in extraengines.KINDS else "neural"
			out[key] = Target(key, kind, name, voice.lang, voice=voice)
		for voice in rhvoice.voices():
			key = "r:" + voice["name"]
			out[key] = Target(
				key,
				"rhvoice",
				"%s (%s)" % (voice["name"], _("Fasih (RHVoice)")),
				voice["lang"],
				synth="rhvoice",
				voiceId=voice["name"],
			)
		if gemini.available():
			for name in gemini.VOICES:
				key = "g:" + name
				out[key] = Target(key, "gemini", "Gemini online: %s" % name, "ar,en", synth="gemini", voiceId=name)
		for entry in nvdaengines.snapshot():
			try:
				synthName, description, voices = entry
			except (TypeError, ValueError):
				continue
			for row in voices:
				try:
					voiceId, display, language = row
				except (TypeError, ValueError):
					continue
				key = "%s%s:%s" % (NVDA, synthName, voiceId)
				name = "%s (%s)" % (display, description)
				out[key] = Target(key, "nvda", name, language or "", synth=synthName, voiceId=voiceId)
		return out

	def voiceInfos(self):
		return OrderedDict((key, VoiceInfo(key, t.displayName, t.language or None)) for key, t in self.targets().items())

	def byRoot(self, root, languageFilter=None):
		result = OrderedDict()
		for key, target in self.targets().items():
			if languageFilter and target.language != languageFilter:
				continue
			if root and root not in target.languages:
				continue
			result[key] = target
		return result

	def resolve(self, key):
		if not key:
			return None
		return self.targets().get(key)

	def enginesFor(self, root):
		from collections import OrderedDict

		out = OrderedDict()
		for target in self.byRoot(root).values():
			if target.engineKey not in out:
				out[target.engineKey] = target.engineName
		return out

	def voicesOfEngine(self, root, engineKey):
		from collections import OrderedDict

		out = OrderedDict()
		for key, target in self.byRoot(root).items():
			if target.engineKey == engineKey:
				out[key] = target
		return out

	def firstFor(self, root, preferNeural=True):
		candidates = list(self.byRoot(root).values())
		if not candidates:
			return None
		if preferNeural:
			for target in candidates:
				if target.kind == "neural":
					return target
		return candidates[0]

	def first(self):
		for target in self.targets().values():
			return target
		return None
