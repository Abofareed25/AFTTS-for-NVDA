# AF TTS for NVDA - the RHVoice engine that Fasih builds on.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# RHVoice is the open-source engine (GPL-2.0, Olga Yakovleva) whose Arabic and
# English voices Fasih packages. Its Windows library and language data ship
# inside this add-on and are called through its own C interface. If anything
# fails to load, those voices simply do not appear and the rest of AF TTS works.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

import ctypes
import os
import shutil
import threading
import zipfile

from logHandler import log

from . import paths

LANGUAGES = {"Arabic": "ar", "ArabicEnglish": "ar", "English": "en", "EnglishGB": "en"}
SKIP_VOICES = {"Elise"}  # French, outside this add-on's scope


class RhvoiceError(Exception):
	pass


_set_sample_rate = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_void_p)
_play_speech = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_uint, ctypes.c_void_p)
_process_mark = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_void_p)
_position = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p)
_play_audio = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_void_p)
_done = ctypes.CFUNCTYPE(None, ctypes.c_void_p)


class Callbacks(ctypes.Structure):
	_fields_ = [
		("set_sample_rate", _set_sample_rate),
		("play_speech", _play_speech),
		("process_mark", _process_mark),
		("word_starts", _position),
		("word_ends", _position),
		("sentence_starts", _position),
		("sentence_ends", _position),
		("play_audio", _play_audio),
		("done", _done),
	]


class InitParams(ctypes.Structure):
	_fields_ = [
		("data_path", ctypes.c_char_p),
		("config_path", ctypes.c_char_p),
		("resource_paths", ctypes.POINTER(ctypes.c_char_p)),
		("callbacks", Callbacks),
		("options", ctypes.c_uint),
	]


class SynthParams(ctypes.Structure):
	_fields_ = [
		("voice_profile", ctypes.c_char_p),
		("absolute_rate", ctypes.c_double),
		("absolute_pitch", ctypes.c_double),
		("absolute_volume", ctypes.c_double),
		("relative_rate", ctypes.c_double),
		("relative_pitch", ctypes.c_double),
		("relative_volume", ctypes.c_double),
		("punctuation_mode", ctypes.c_int),
		("punctuation_list", ctypes.c_char_p),
		("capitals_mode", ctypes.c_int),
		("flags", ctypes.c_int),
	]


class VoiceInfo(ctypes.Structure):
	_fields_ = [
		("language", ctypes.c_char_p),
		("name", ctypes.c_char_p),
		("gender", ctypes.c_int),
		("country", ctypes.c_char_p),
	]


def dataDir():
	return os.path.join(paths.vendorDir(), "rhvoice", "data")


def libDir():
	return os.path.join(paths.vendorDir(), "rhvoice", "lib")


def importedDir():
	"""Where the voice packs he imports are kept, outside the add-on so they survive an update."""
	return paths.rhvoiceVoicesDir()


def imported():
	"""The names of the voice packs he imported."""
	out = []
	try:
		for name in sorted(os.listdir(importedDir())):
			if os.path.isfile(os.path.join(importedDir(), name, "voice.info")):
				out.append(name)
	except OSError:
		pass
	return out


def _findVoiceFolder(root):
	for dirpath, _dirnames, filenames in os.walk(root):
		if "voice.info" in filenames:
			return dirpath
	return None


def _voiceName(folder):
	try:
		with open(os.path.join(folder, "voice.info"), "r", encoding="utf-8", errors="replace") as f:
			for line in f:
				if line.strip().startswith("name="):
					return line.split("=", 1)[1].strip() or os.path.basename(folder)
	except OSError:
		pass
	return os.path.basename(folder.rstrip("\\/"))


def importPack(path):
	"""Take a voice pack (a zip or a folder) and make its voice ready to use. Returns the voice name."""
	work = None
	if os.path.isdir(path):
		folder = _findVoiceFolder(path)
	elif zipfile.is_zipfile(path):
		work = os.path.join(paths.tempDir(), "rhvoice-import")
		shutil.rmtree(work, ignore_errors=True)
		os.makedirs(work, exist_ok=True)
		try:
			with zipfile.ZipFile(path) as archive:
				archive.extractall(work)
		except Exception as error:
			shutil.rmtree(work, ignore_errors=True)
			raise RhvoiceError(_("That pack could not be opened: %s") % (error,))
		folder = _findVoiceFolder(work)
	else:
		raise RhvoiceError(_("That file is not a voice pack."))
	if folder is None:
		if work:
			shutil.rmtree(work, ignore_errors=True)
		raise RhvoiceError(_("No voice was found in that pack."))
	name = _voiceName(folder)
	target = os.path.join(importedDir(), name)
	try:
		shutil.rmtree(target, ignore_errors=True)
		shutil.copytree(folder, target)
	except Exception as error:
		raise RhvoiceError(_("The voice could not be saved: %s") % (error,))
	finally:
		if work:
			shutil.rmtree(work, ignore_errors=True)
	# Start the engine again so it reads the new folder.
	shutdown()
	log.info("AF TTS: imported the RHVoice voice %s" % name)
	return name


def voiceFolder(name):
	"""Where a voice's files are: his imported copy first, then the one in the add-on."""
	for base in (importedDir(), dataDir()):
		folder = os.path.join(base, name)
		if os.path.isfile(os.path.join(folder, "voice.info")):
			return folder
	return None


def exportVoice(name, targetPath):
	"""Write one voice to a zip he can keep or move to another computer."""
	folder = voiceFolder(name)
	if folder is None:
		raise RhvoiceError(_("That voice is not on this computer."))
	with zipfile.ZipFile(targetPath, "w", zipfile.ZIP_DEFLATED) as archive:
		for entry in sorted(os.listdir(folder)):
			source = os.path.join(folder, entry)
			if os.path.isfile(source):
				archive.write(source, os.path.join(name, entry))
	return targetPath


def removeVoice(name):
	"""Remove a voice he imported. The ones that come with the add-on stay."""
	folder = os.path.join(importedDir(), name)
	if not os.path.isdir(folder):
		return False
	shutil.rmtree(folder, ignore_errors=True)
	shutdown()
	return True


def available():
	"""True when the engine's library and its data are both in this build."""
	return os.path.isfile(os.path.join(libDir(), "RHVoice.dll")) and os.path.isdir(dataDir())


def _text(value):
	return value.decode("utf-8", "replace") if value else ""


class Engine:
	"""One RHVoice engine, started the first time a voice is used."""

	def __init__(self):
		self._api = None
		self._engine = None
		self._lock = threading.RLock()
		self._chunks = []
		self._rate = 24000
		self._error = None
		self._keep = []

	def _start(self):
		if self._engine:
			return self._engine
		if self._error:
			raise RhvoiceError(self._error)
		if not available():
			self._error = _("The RHVoice engine is not part of this build.")
			raise RhvoiceError(self._error)
		try:
			os.add_dll_directory(libDir())
		except (AttributeError, OSError):
			pass
		try:
			api = ctypes.CDLL(os.path.join(libDir(), "RHVoice.dll"))
			api.RHVoice_get_version.restype = ctypes.c_char_p
			api.RHVoice_new_tts_engine.restype = ctypes.c_void_p
			api.RHVoice_new_tts_engine.argtypes = [ctypes.POINTER(InitParams)]
			api.RHVoice_delete_tts_engine.argtypes = [ctypes.c_void_p]
			api.RHVoice_get_number_of_voices.restype = ctypes.c_uint
			api.RHVoice_get_number_of_voices.argtypes = [ctypes.c_void_p]
			api.RHVoice_get_voices.restype = ctypes.POINTER(VoiceInfo)
			api.RHVoice_get_voices.argtypes = [ctypes.c_void_p]
			api.RHVoice_new_message.restype = ctypes.c_void_p
			api.RHVoice_new_message.argtypes = [
				ctypes.c_void_p,
				ctypes.c_char_p,
				ctypes.c_uint,
				ctypes.c_int,
				ctypes.POINTER(SynthParams),
				ctypes.c_void_p,
			]
			api.RHVoice_speak.restype = ctypes.c_int
			api.RHVoice_speak.argtypes = [ctypes.c_void_p]
			api.RHVoice_delete_message.argtypes = [ctypes.c_void_p]
		except Exception as error:
			self._error = _("The RHVoice engine could not be loaded: %s") % (error,)
			log.error("AF TTS: RHVoice load failed", exc_info=True)
			raise RhvoiceError(self._error)

		self._api = api
		configPath = os.path.join(paths.dataDir(), "rhvoice")
		try:
			os.makedirs(configPath, exist_ok=True)
		except OSError:
			configPath = paths.dataDir()

		def setSampleRate(sampleRate, userData):
			self._rate = int(sampleRate) or 24000
			return 1

		def playSpeech(samples, count, userData):
			try:
				self._chunks.append(ctypes.string_at(samples, count * 2))
			except Exception:
				return 0
			return 1

		def nothingInt(*args):
			return 1

		def nothing(*args):
			return None

		callbacks = Callbacks(
			_set_sample_rate(setSampleRate),
			_play_speech(playSpeech),
			_process_mark(nothingInt),
			_position(nothingInt),
			_position(nothingInt),
			_position(nothingInt),
			_position(nothingInt),
			_play_audio(nothingInt),
			_done(nothing),
		)
		# The callbacks must stay alive as long as the engine does.
		self._keep.append(callbacks)
		params = InitParams()
		params.data_path = dataDir().encode("utf-8")
		params.config_path = configPath.encode("utf-8")
		# The voices that come with the add-on, plus the packs he imports.
		paths_ = [dataDir().encode("utf-8"), importedDir().encode("utf-8"), None]
		resourceArray = (ctypes.c_char_p * len(paths_))(*paths_)
		self._keep.append(resourceArray)
		params.resource_paths = ctypes.cast(resourceArray, ctypes.POINTER(ctypes.c_char_p))
		params.callbacks = callbacks
		params.options = 1  # preload the voices, so the first sentence is quick
		engine = api.RHVoice_new_tts_engine(ctypes.byref(params))
		if not engine:
			self._error = _("The RHVoice engine could not start with its data.")
			raise RhvoiceError(self._error)
		self._engine = engine
		try:
			log.info("AF TTS: RHVoice %s is ready" % _text(api.RHVoice_get_version()))
		except Exception:
			pass
		return engine

	def voices(self):
		"""Every Arabic and English voice the engine carries."""
		out = []
		try:
			engine = self._start()
		except RhvoiceError:
			return out
		try:
			count = self._api.RHVoice_get_number_of_voices(engine)
			rows = self._api.RHVoice_get_voices(engine)
		except Exception:
			log.debugWarning("AF TTS: could not read the RHVoice voices", exc_info=True)
			return out
		for index in range(count):
			try:
				info = rows[index]
				name = _text(info.name)
				language = _text(info.language)
			except Exception:
				continue
			if not name or name in SKIP_VOICES:
				continue
			root = LANGUAGES.get(language)
			if not root:
				continue
			out.append({"name": name, "language": language, "lang": root, "gender": int(info.gender or 0)})
		return out

	def synth(self, voiceName, text, rate=50, pitch=50, volume=100):
		"""Speak one piece of text. Returns (16-bit sound bytes, sample rate)."""
		if not text or not text.strip():
			return b"", 24000
		engine = self._start()
		with self._lock:
			self._chunks = []
			self._rate = 24000
			params = SynthParams()
			params.voice_profile = voiceName.encode("utf-8")
			params.absolute_rate = max(-1.0, min(1.0, (float(rate) - 50.0) / 50.0))
			params.absolute_pitch = max(-1.0, min(1.0, (float(pitch) - 50.0) / 50.0))
			params.absolute_volume = 0.0
			params.relative_rate = 1.0
			params.relative_pitch = 1.0
			params.relative_volume = max(0.0, min(1.0, float(volume) / 100.0))
			params.punctuation_mode = 0
			params.capitals_mode = 0
			params.flags = 0
			data = text.encode("utf-8")
			message = self._api.RHVoice_new_message(engine, data, len(data), 0, ctypes.byref(params), None)
			if not message:
				raise RhvoiceError(_("RHVoice could not take this text."))
			try:
				self._api.RHVoice_speak(message)
			finally:
				try:
					self._api.RHVoice_delete_message(message)
				except Exception:
					pass
			if not self._chunks:
				raise RhvoiceError(_("RHVoice produced no sound for this text."))
			sound = b"".join(self._chunks)
			self._chunks = []
			return sound, self._rate

	def stop(self):
		self._chunks = []

	def close(self):
		if self._engine and self._api:
			try:
				self._api.RHVoice_delete_tts_engine(self._engine)
			except Exception:
				pass
		self._engine = None


_engine = None


def engine():
	global _engine
	if _engine is None:
		_engine = Engine()
	return _engine


def voices():
	try:
		return engine().voices()
	except Exception:
		log.debugWarning("AF TTS: RHVoice voices are not available", exc_info=True)
		return []


def synth(voiceName, text, rate=50, pitch=50, volume=100):
	return engine().synth(voiceName, text, rate, pitch, volume)


def shutdown():
	global _engine
	if _engine is not None:
		_engine.close()
		_engine = None
