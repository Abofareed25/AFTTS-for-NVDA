# AF TTS for NVDA - the catalogue of downloadable voices.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# Every voice below is an open-source speech engine and a voice published by the
# engine's own authors. Nothing here is bundled in the add-on: a voice is
# downloaded from its publisher only when the user asks for it.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message


BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/"
VOCAB_BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/vocoder-models/"

# Extra files some engines need, kept once in the shared folder.
SHARED = {
	"lexicon-en-us": (BASE + "lexicon-en-us.txt", "lexicon-en-us.txt", 2),
	"vocos": (VOCAB_BASE + "vocos-22khz-univ.onnx", "vocos-22khz-univ.onnx", 21),
}

# The Meta MMS Arabic voice is CC BY-NC 4.0, so it is not bundled: it is downloaded from the
# address below, published as the "voices" release on the project's GitHub page. Left as None, the row
# is not offered at all.
MMS_ARABIC_URL = "https://github.com/Abofareed25/AFTTS-for-NVDA/releases/download/voices/mms-ara-onnx.tar.bz2"
MMS_ARABIC_ARCHIVE = "mms-ara-onnx.tar.bz2"

ENGINES = {
	"vits": {
		"name": _("Piper VITS"),
		"license": "MIT (rhasspy/piper, k2-fsa/sherpa-onnx)",
	},
	"kokoro": {"name": _("Kokoro"), "license": "Apache-2.0 (hexgrad/Kokoro-82M)"},
	"kitten": {"name": _("KittenTTS"), "license": "Apache-2.0 (KittenML/KittenTTS)"},
	"matcha": {"name": _("Matcha-TTS"), "license": "MIT (shivammehta25/Matcha-TTS)"},
	"supertonic": {"name": _("Supertonic 3"), "license": "MIT (Supertone)"},
	"pocket": {"name": _("PocketTTS"), "license": "CC BY 4.0 (kyutai)"},
	"fasihpack": {"name": _("Fasih (RHVoice) voices"), "license": "GPL-3.0 (Fasih, Riad Assoum; RHVoice)"},
	"rhvoicepack": {"name": _("RHVoice voices"), "license": "GPL-2.0 (the RHVoice project)"},
	"tinyvoca": {
		"name": _("TinyVoca"),
		"license": "Apache-2.0 (the tiny-voca models; engine GPL-3.0 from Fasih)",
	},
	"phonon": {"name": _("Phonon"), "license": "GPL-2.0 (OnjLouis/phononNVDA)"},
	"cadence": {"name": _("Cadence Pulse"), "license": "Cadence Pulse Software License Agreement 1.0 (proprietary, integration with attribution)"},
}

# key, name, lang, kind, archive, megabytes, quality, speakers, extra shared files, note
_TABLE = [
	# ---- Arabic ----
	("ar-kareem-medium", "Kareem, Jordan (medium)", "ar", "vits", "vits-piper-ar_JO-kareem-medium-int8.tar.bz2", 19, "medium", 1, (),
	 "Modern Standard Arabic, male. Piper voice trained on Jordanian Arabic."),
	("ar-kareem-low", "Kareem, Jordan (low, fastest)", "ar", "vits", "vits-piper-ar_JO-kareem-low-int8.tar.bz2", 20, "low", 1, (),
	 "The lightest Arabic voice: starts almost instantly and keeps up with fast reading."),
	("ar-dii", "Dii, Saudi (high)", "ar", "vits", "vits-piper-ar_JO-SA_dii-high-int8.tar.bz2", 20, "high", 1, (),
	 "High quality Saudi Arabic, male."),
	("ar-miro", "Miro, Saudi (high)", "ar", "vits", "vits-piper-ar_JO-SA_miro-high-int8.tar.bz2", 21, "high", 1, (),
	 "High quality Saudi Arabic, male."),
	("ar-miro2", "Miro V2, Saudi (high)", "ar", "vits", "vits-piper-ar_JO-SA_miro_V2-high-int8.tar.bz2", 20, "high", 1, (),
	 "The second Miro model, with a clearer tone."),
	("ar-nabra", "Nabra 82M, MSA", "ar", "kokoro", "nabra-82m-arabic-int8.tar.bz2", 78, "high", 1, (),
	 "Arabic neural voice built on the Nabra 82M model."),
	("ar-supertonic", "Supertonic Arabic (10 speakers)", "ar", "supertonic", "sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2", 129, "high", 10, (),
	 "Ten speakers. Supertonic publishes Arabic and English in one model, so downloading either of its two rows brings both; nothing else is bundled with it."),
	# ---- English ----
	("en-kokoro", "Kokoro v0.19 (11 speakers)", "en", "kokoro", "kokoro-int8-en-v0_19.tar.bz2", 98, "high", 11, ("lexicon-en-us",),
	 "Eleven English speakers of the Kokoro model."),
	("en-kokoro-multi", "Kokoro v1.1 (103 speakers)", "en", "kokoro", "kokoro-int8-multi-lang-v1_1.tar.bz2", 141, "high", 103, ("lexicon-en-us",),
	 "The multilingual Kokoro with 103 speakers; the English ones are listed here."),
	("en-kitten-nano", "KittenTTS nano 0.8", "en", "kitten", "kitten-nano-en-v0_8-int8.tar.bz2", 29, "medium", 1, ("lexicon-en-us",),
	 "Very small English neural voice."),
	("en-kitten-micro", "KittenTTS micro 0.8", "en", "kitten", "kitten-micro-en-v0_8.tar.bz2", 42, "medium", 1, ("lexicon-en-us",),
	 "Small English neural voice, a little larger than nano."),
	("en-kitten-mini", "KittenTTS mini 0.8", "en", "kitten", "kitten-mini-en-v0_8.tar.bz2", 64, "high", 1, ("lexicon-en-us",),
	 "The largest KittenTTS English voice."),
	("en-amy", "Amy, US (medium)", "en", "vits", "vits-piper-en_US-amy-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice, American English, female."),
	("en-amy-low", "Amy, US (low, fastest)", "en", "vits", "vits-piper-en_US-amy-low-int8.tar.bz2", 20, "low", 1, (),
	 "The lightest English voice."),
	("en-lessac", "Lessac, US (medium)", "en", "vits", "vits-piper-en_US-lessac-medium-int8.tar.bz2", 19, "medium", 1, (),
	 "Piper voice, American English, female, very clear."),
	("en-lessac-high", "Lessac, US (high)", "en", "vits", "vits-piper-en_US-lessac-high-int8.tar.bz2", 33, "high", 1, (),
	 "The high quality Lessac model."),
	("en-ryan", "Ryan, US (medium)", "en", "vits", "vits-piper-en_US-ryan-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice, American English, male."),
	("en-ryan-high", "Ryan, US (high)", "en", "vits", "vits-piper-en_US-ryan-high-int8.tar.bz2", 32, "high", 1, (),
	 "The high quality Ryan model."),
	("en-joe", "Joe, US (medium)", "en", "vits", "vits-piper-en_US-joe-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice, American English, male."),
	("en-hfc-female", "HFC Female, US (medium)", "en", "vits", "vits-piper-en_US-hfc_female-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice, American English, female."),
	("en-hfc-male", "HFC Male, US (medium)", "en", "vits", "vits-piper-en_US-hfc_male-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice, American English, male."),
	("en-ljspeech", "LJSpeech, US (medium)", "en", "vits", "vits-piper-en_US-ljspeech-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice trained on the LJSpeech corpus."),
	("en-libritts", "LibriTTS-R, US (many speakers)", "en", "vits", "vits-piper-en_US-libritts_r-medium-int8.tar.bz2", 22, "medium", 904, (),
	 "Hundreds of speakers in one model; the speaker is chosen in Manage voices."),
	("en-kristin", "Kristin, US (medium)", "en", "vits", "vits-piper-en_US-kristin-medium-int8.tar.bz2", 19, "medium", 1, (),
	 "Piper voice, American English, female."),
	("en-norman", "Norman, US (medium)", "en", "vits", "vits-piper-en_US-norman-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice, American English, male."),
	("en-john", "John, US (medium)", "en", "vits", "vits-piper-en_US-john-medium-int8.tar.bz2", 19, "medium", 1, (),
	 "Piper voice, American English, male."),
	("en-bryce", "Bryce, US (medium)", "en", "vits", "vits-piper-en_US-bryce-medium-int8.tar.bz2", 19, "medium", 1, (),
	 "Piper voice, American English, male."),
	("en-sam", "Sam, US (medium)", "en", "vits", "vits-piper-en_US-sam-medium-int8.tar.bz2", 19, "medium", 1, (),
	 "Piper voice, American English, male."),
	("en-kathleen", "Kathleen, US (low)", "en", "vits", "vits-piper-en_US-kathleen-low-int8.tar.bz2", 20, "low", 1, (),
	 "Piper voice, American English, female, light and fast."),
	("en-kusal", "Kusal, US (medium)", "en", "vits", "vits-piper-en_US-kusal-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice, American English, male."),
	("en-danny", "Danny, US (low)", "en", "vits", "vits-piper-en_US-danny-low-int8.tar.bz2", 20, "low", 1, (),
	 "Piper voice, American English, male, light."),
	("en-arctic", "CMU Arctic, US (18 speakers)", "en", "vits", "vits-piper-en_US-arctic-medium-int8.tar.bz2", 22, "medium", 18, (),
	 "Eighteen speakers in one model."),
	("en-l2arctic", "L2-ARCTIC, US (24 speakers)", "en", "vits", "vits-piper-en_US-l2arctic-medium-int8.tar.bz2", 22, "medium", 24, (),
	 "Twenty-four speakers in one model."),
	("en-alba", "Alba, UK (medium)", "en", "vits", "vits-piper-en_GB-alba-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice, British English, female."),
	("en-jenny", "Jenny, UK (medium)", "en", "vits", "vits-piper-en_GB-jenny_dioco-medium-int8.tar.bz2", 19, "medium", 1, (),
	 "Piper voice, British English, female."),
	("en-cori", "Cori, UK (medium)", "en", "vits", "vits-piper-en_GB-cori-medium-int8.tar.bz2", 19, "medium", 1, (),
	 "Piper voice, British English, female."),
	("en-cori-high", "Cori, UK (high)", "en", "vits", "vits-piper-en_GB-cori-high-int8.tar.bz2", 33, "high", 1, (),
	 "The high quality Cori model."),
	("en-alan", "Alan, UK (medium)", "en", "vits", "vits-piper-en_GB-alan-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice, British English, male."),
	("en-northern-male", "Northern English Male, UK (medium)", "en", "vits", "vits-piper-en_GB-northern_english_male-medium-int8.tar.bz2", 20, "medium", 1, (),
	 "Piper voice, British English, male."),
	("en-aru", "Aru, UK (medium)", "en", "vits", "vits-piper-en_GB-aru-medium-int8.tar.bz2", 22, "medium", 1, (),
	 "Piper voice, British English."),
	("en-southern-female", "Southern English Female, UK (low)", "en", "vits", "vits-piper-en_GB-southern_english_female-low-int8.tar.bz2", 21, "low", 1, (),
	 "Piper voice, British English, female, light."),
	("en-matcha", "LJSpeech, Matcha-TTS", "en", "matcha", "matcha-icefall-en_US-ljspeech.tar.bz2", 76, "high", 1, ("lexicon-en-us", "vocos"),
	 "Matcha-TTS with the Vocos vocoder, American English."),
	("en-melo", "MeloTTS English", "en", "vits", "vits-melo-tts-en.tar.bz2", 155, "high", 1, (),
	 "MeloTTS by MyShell, American English."),
	("en-vits-ljs", "LJSpeech, VITS", "en", "vits", "vits-ljs.tar.bz2", 103, "high", 1, (),
	 "The k2-fsa VITS export of LJSpeech."),
	("en-vits-vctk", "VCTK, VITS (many speakers)", "en", "vits", "vits-vctk.tar.bz2", 144, "high", 109, (),
	 "A hundred and nine speakers of the VCTK corpus."),
	("en-coqui-ljs", "Coqui LJSpeech, VITS", "en", "vits", "vits-coqui-en-ljspeech.tar.bz2", 110, "high", 1, (),
	 "The Coqui VITS export of LJSpeech."),
	("en-coqui-vctk", "Coqui VCTK, VITS (many speakers)", "en", "vits", "vits-coqui-en-vctk.tar.bz2", 116, "high", 109, (),
	 "The Coqui VITS export of VCTK."),
	("en-mms", "MMS English (Meta)", "en", "vits", "vits-mms-eng.tar.bz2", 102, "high", 1, (),
	 "Meta's Massively Multilingual Speech model, English."),
	("en-supertonic", "Supertonic English (10 speakers)", "en", "supertonic", "sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2", 129, "high", 10, (),
	 "Ten speakers. Supertonic publishes Arabic and English in one model, so downloading either of its two rows brings both."),
	("en-pocket", "PocketTTS English", "en", "pocket", "sherpa-onnx-pocket-tts-int8-2026-01-26.tar.bz2", 98, "high", 1, (),
	 "A small English neural voice by Kyutai, speaking in its Loona voice: the reference clip ships with the add-on "
	 "(CC BY 4.0, credited in NOTICE)."),
]


class Voice:
	__slots__ = (
		"key", "name", "lang", "kind", "archive", "mb", "quality", "speakers",
		"extra", "note", "license", "speaker", "address", "sample", "folder", "engineId",
	)

	def __init__(self, key, name, lang, kind, archive, mb, quality, speakers, extra, note, url=None, sample=None):
		self.key = key
		self.name = name
		self.lang = lang
		self.kind = kind
		self.archive = archive
		self.mb = mb
		self.quality = quality
		self.speakers = speakers
		self.extra = extra
		self.note = note
		self.license = ENGINES[kind]["license"]
		self.speaker = None
		# A voice pack is fetched from its publisher's own address, not from the sherpa-onnx release.
		self.address = url
		self.sample = sample
		# The folder an archive unpacks to, when it does not carry the archive's own name.
		self.folder = None
		# The name the engine knows this voice by ("tinyvoca:ar21:sm3"); None for the sherpa-onnx voices.
		self.engineId = None

	@property
	def engineName(self):
		return ENGINES[self.kind]["name"]

	@property
	def dirName(self):
		if self.folder:
			return self.folder
		for ending in (".tar.bz2", ".zip"):
			if self.archive.endswith(ending):
				return self.archive[: -len(ending)]
		return self.archive

	@property
	def isPack(self):
		return self.kind in ("fasihpack", "rhvoicepack")

	@property
	def url(self):
		return self.address or (BASE + self.archive)

	def __repr__(self):
		return f"Voice({self.key!r})"


def _mmsArabicRow():
	if not MMS_ARABIC_URL:
		return None
	row = Voice(
		"ar-mms",
		_("MMS Arabic (Meta)"),
		"ar",
		"vits",
		MMS_ARABIC_ARCHIVE,
		103,
		"high",
		1,
		(),
		_(
			"Meta's MMS Arabic voice, converted to ONNX for AF TTS. Licence CC BY-NC 4.0 "
			"(https://creativecommons.org/licenses/by-nc/4.0/): attribution to Meta is required and "
			"commercial use is not allowed. Not part of the add-on package; downloaded separately."
		),
		MMS_ARABIC_URL,
	)
	# The engine kind is vits, but this voice's licence is Meta's, not the engine's.
	row.license = "CC BY-NC 4.0 (Meta, facebook/mms-tts-ara)"
	row.folder = "mms-ara"
	return row


def _build():
	out = []
	extra = _mmsArabicRow()
	if extra is not None:
		out.append(extra)
	for row in _TABLE:
		voice = Voice(*row)
		if voice.kind == "supertonic" and voice.speakers > 1:
			# One row per speaker, so each can be downloaded, heard and removed on its own.
			baseName = voice.name.split(" (")[0]
			for index in range(1, voice.speakers + 1):
				one = Voice(*row)
				one.key = "%s-%d" % (voice.key, index)
				one.name = "%s, speaker %d" % (baseName, index)
				one.speakers = 1
				one.speaker = index - 1
				one.note = _("Speaker %d of %d in the Supertonic model.") % (index, voice.speakers)
				out.append(one)
			continue
		out.append(voice)
	out.extend(_tinyVocaRows())
	out.extend(_phononRows())
	out.extend(_cadenceRows())
	return out


def _tinyVocaRows():
	"""One row per TinyVoca voice: its models are downloaded one at a time, each with its own checksum."""
	try:
		from . import tinyvocastore

		rows = tinyvocastore.rows()
	except Exception:
		return []
	out = []
	for row in rows:
		voice = Voice(
			row["key"], row["name"], row["lang"], "tinyvoca", row["key"] + ".onnx", row["mb"], "high", 1, (),
			row["note"],
		)
		voice.engineId = row["engineId"]
		voice.license = row["license"]
		out.append(voice)
	return out


def _phononRows():
	"""One row per Phonon voice: Gradium's model, downloaded on request with its attribution."""
	try:
		from . import phononstore

		rows = phononstore.rows()
	except Exception:
		return []
	out = []
	for row in rows:
		voice = Voice(
			row["key"], row["name"], row["lang"], "phonon", row["key"] + ".zip", row["mb"], "high", 1, (),
			row["note"],
		)
		voice.engineId = row["engineId"]
		voice.license = row["license"]
		out.append(voice)
	return out


def _cadenceRows():
	"""One row per Cadence Pulse voice: a small proprietary engine, free to use, downloaded with attribution."""
	try:
		from . import cadencestore

		rows = cadencestore.rows()
	except Exception:
		return []
	out = []
	for row in rows:
		voice = Voice(
			row["key"], row["name"], row["lang"], "cadence", row["key"] + ".bin", row["mb"], "high", 1, (),
			row["note"],
		)
		voice.engineId = row["engineId"]
		voice.license = row["license"]
		out.append(voice)
	return out


VOICES = _build()
BY_KEY = {v.key: v for v in VOICES}


def get(key):
	return BY_KEY.get(key)


def langName(lang):
	if lang == "ar":
		return _("Arabic")
	if lang == "en":
		return _("English")
	return lang or ""


def enginesFor(lang=None):
	seen = []
	for v in VOICES:
		if lang and v.lang != lang:
			continue
		if v.engineName not in seen:
			seen.append(v.engineName)
	return seen


def languages():
	seen = []
	for v in VOICES:
		if v.lang not in seen:
			seen.append(v.lang)
	return seen


def qualities():
	seen = []
	for v in VOICES:
		if v.quality not in seen:
			seen.append(v.quality)
	return seen


_REMOTE_KEYS = set()


def addRemote(entries):
	"""Add voices found on the publisher's release page that are not built in yet."""
	for entry in entries or []:
		try:
			key = entry["key"]
			if key in BY_KEY or key in _REMOTE_KEYS:
				continue
			voice = Voice(
				key,
				entry["name"],
				entry["lang"],
				entry["kind"],
				entry["archive"],
				int(entry.get("mb") or 1),
				entry.get("quality") or "medium",
				int(entry.get("speakers") or 1),
				tuple(entry.get("extra") or ()),
				entry.get("note") or "",
				entry.get("url"),
				entry.get("sample"),
			)
		except Exception:
			continue
		if voice.kind not in ENGINES:
			continue
		# A voice of an engine of its own names the engine's voice, and carries its own licence.
		voice.engineId = entry.get("engineId") or None
		voice.license = entry.get("license") or voice.license
		voice.folder = entry.get("folder") or None
		VOICES.append(voice)
		BY_KEY[key] = voice
		_REMOTE_KEYS.add(key)
