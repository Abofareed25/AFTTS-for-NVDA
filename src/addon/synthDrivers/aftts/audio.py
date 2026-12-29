# AF TTS for NVDA - sending generated sound to the speakers.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import array

import nvwave
from logHandler import log


def _toPcm(samples, gain=1.0):
	"""Float samples to 16-bit sound, built in one pass: a long sentence is hundreds of thousands of samples."""
	clamp = lambda value: 32767 if value > 32767 else (-32768 if value < -32768 else value)
	buf = array.array("h", (clamp(int(sample * 32767.0 * gain)) for sample in samples))
	return buf.tobytes()


def _scalePcm16(pcm, gain):
	"""Lower the volume of sound that is already 16-bit."""
	clamp = lambda value: 32767 if value > 32767 else (-32768 if value < -32768 else value)
	source = array.array("h")
	source.frombytes(pcm[: len(pcm) - (len(pcm) % 2)])
	out = array.array("h", (clamp(int(value * gain)) for value in source))
	return out.tobytes()


class Speaker:
	"""One output stream, reopened when the sample rate changes."""

	def __init__(self):
		self._player = None
		self._rate = None

	def _ensure(self, rate):
		if self._player is not None and self._rate == rate:
			return self._player
		self.close()
		self._player = nvwave.WavePlayer(
			channels=1,
			samplesPerSec=int(rate),
			bitsPerSample=16,
			wantDucking=True,
		)
		self._rate = int(rate)
		return self._player

	def play(self, samples, rate, onDone=None, volume=100):
		try:
			player = self._ensure(rate)
			gain = max(0.0, min(1.0, float(volume) / 100.0))
			player.feed(_toPcm(samples, gain), onDone=onDone)
			return True
		except Exception:
			log.debugWarning("AF TTS: could not play audio", exc_info=True)
			return False

	def playPcm16(self, pcm, rate, onDone=None, volume=100):
		try:
			player = self._ensure(rate)
			gain = max(0.0, min(1.0, float(volume) / 100.0))
			if gain < 0.999:
				pcm = _scalePcm16(pcm, gain)
			player.feed(pcm, onDone=onDone)
			return True
		except Exception:
			log.debugWarning("AF TTS: could not play audio", exc_info=True)
			return False

	def playSilence(self, rate, milliseconds):
		if milliseconds <= 0:
			return
		try:
			player = self._ensure(rate)
			frames = int(int(rate) * milliseconds / 1000.0)
			player.feed(b"\x00\x00" * frames)
		except Exception:
			pass

	def sync(self):
		if self._player is not None:
			try:
				self._player.sync()
			except Exception:
				pass

	def stop(self):
		if self._player is not None:
			try:
				self._player.stop()
			except Exception:
				pass

	def close(self):
		if self._player is not None:
			try:
				self._player.close()
			except Exception:
				pass
			self._player = None
			self._rate = None


def playFile(path, asynchronous=True):
	try:
		nvwave.playWaveFile(path, asynchronous)
		return True
	except Exception:
		log.debugWarning("AF TTS: could not play %s" % path, exc_info=True)
		return False
