# AF TTS for NVDA - hearing a voice before using it.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

import array
import os
import wave

import speech
from logHandler import log

from . import audio, extraengines, nvdaengines, paths, rhvoice, store

SAMPLE_TEXT = {
	"ar": "مرحبًا، هذا صوت {name} من إف تي تي إس.",
	"en": "Hello, this is {name}.",
}

DEFAULT_TEXT = {
	"ar": "مرحبًا بكم في إف تي تي إس.",
	"en": "Welcome to AF TTS.",
}


def shippedPath(key):
	return os.path.join(paths.samplesDir(), key + ".wav")


def userSamplesDir():
	folder = os.path.join(paths.dataDir(), "samples")
	try:
		os.makedirs(folder, exist_ok=True)
	except OSError:
		pass
	return folder


def userPath(key):
	return os.path.join(userSamplesDir(), key + ".wav")


def samplePath(key):
	for path in (shippedPath(key), userPath(key)):
		if os.path.isfile(path) and os.path.getsize(path) > 1024:
			return path
	return None


def hasShipped(key):
	path = shippedPath(key)
	return os.path.isfile(path) and os.path.getsize(path) > 1024


def sampleText(lang, name):
	table = SAMPLE_TEXT if lang in SAMPLE_TEXT else DEFAULT_TEXT
	return table.get(lang, DEFAULT_TEXT["en"]).format(name=name)


def _shortName(name):
	return (name or "").split("(")[0].strip()


def writeWav(path, samples, rate):
	clamp = lambda value: 32767 if value > 32767 else (-32768 if value < -32768 else value)
	buf = array.array("h", (clamp(int(sample * 32767.0)) for sample in samples)).tobytes()
	with wave.open(path, "wb") as w:
		w.setnchannels(1)
		w.setsampwidth(2)
		w.setframerate(int(rate))
		w.writeframes(bytes(buf))


def ensureSample(target, registry):
	"""Make a sample for a downloaded voice and keep it, so Listen always has one."""
	if target is not None and target.kind in extraengines.KINDS:
		existing = samplePath(target.voice.key)
		if existing:
			return existing
		if not store.isInstalled(target.voice):
			return None
		path = userPath(target.voice.key)
		try:
			pcm, rate = extraengines.synth(
				target.kind,
				target.voice.engineId,
				sampleText(target.voice.lang, _shortName(target.voice.name)),
			)
			if not pcm:
				return None
			writeWav(path, array.array("h", pcm[: len(pcm) // 2 * 2]), rate)
			return path
		except Exception:
			log.debugWarning("AF TTS: could not make a sample for %s" % target.voice.key, exc_info=True)
			return None
	if target is None or target.kind != "neural":
		return None
	existing = samplePath(target.voice.key)
	if existing:
		return existing
	voice = target.voice
	if not store.isInstalled(voice):
		return None
	path = userPath(voice.key)
	try:
		speaker = voice.speaker if getattr(voice, "speaker", None) is not None else store.getSpeaker(target.key)
		samples, rate = registry.neural.synth(
			voice, sampleText(voice.lang, _shortName(voice.name)), 50, speaker
		)
		writeWav(path, samples, rate)
		return path
	except Exception:
		log.debugWarning("AF TTS: could not make a sample for %s" % voice.key, exc_info=True)
		return None


def play(target, registry, rate=50, volume=100):
	"""Play a sample of one voice. Returns a short message for the user."""
	if target is None:
		return _("Choose a voice first.")
	if target.kind == "neural":
		voice = target.voice
		path = samplePath(voice.key)
		if path:
			audio.playFile(path)
			return _("Playing the sample of %s.") % voice.name
		if not store.isInstalled(voice):
			return _("Download %s first to hear it.") % voice.name
		path = ensureSample(target, registry)
		if path:
			audio.playFile(path)
			return _("Playing the sample of %s.") % voice.name
		return _("The sample of %s could not be made.") % voice.name
	if target.kind in extraengines.KINDS:
		voice = target.voice
		# A sample the publisher made of this very voice plays without downloading anything.
		path = samplePath(voice.key)
		if path:
			audio.playFile(path)
			return _("Playing the sample of %s.") % voice.name
		if not store.isInstalled(voice):
			return _("Download %s first to hear it.") % voice.name
		path = ensureSample(target, registry)
		if path:
			audio.playFile(path)
			return _("Playing the sample of %s.") % voice.name
		return _("The sample of %s could not be made.") % voice.name
	if target.kind == "rhvoice":
		try:
			speech.cancelSpeech()
		except Exception:
			pass
		try:
			lang = (target.language or "ar").split("_")[0].lower()
			sound, soundRate = rhvoice.synth(
				target.voiceId, sampleText(lang, _shortName(target.displayName)), rate
			)
		except Exception:
			log.debugWarning("AF TTS: could not make an RHVoice sample", exc_info=True)
			return _("This voice could not be played.")
		if not sound:
			return _("This voice could not be played.")
		speaker = audio.Speaker()
		try:
			speaker.playPcm16(sound, soundRate, volume=volume)
			speaker.sync()
		finally:
			speaker.close()
		return _("Playing the sample of %s.") % target.displayName
	driver = nvdaengines.instance(target.synth)
	if driver is None:
		return _("That synthesizer is not available.")
	try:
		speech.cancelSpeech()
	except Exception:
		pass
	try:
		if target.voiceId:
			driver.voice = target.voiceId
		if driver.isSupported("rate"):
			driver.rate = rate
		lang = (target.language or "").split("_")[0].lower()
		driver.speak([sampleText(lang, _shortName(target.displayName))])
		return _("Playing the sample of %s.") % target.displayName
	except Exception:
		log.exception("AF TTS: could not play the sample")
		return _("This voice could not be played.")
