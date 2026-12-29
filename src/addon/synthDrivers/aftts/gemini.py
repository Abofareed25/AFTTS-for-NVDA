# AF TTS for NVDA - the online Gemini voice.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# Gemini is an online voice: it needs the user's own Google AI Studio key and an
# internet connection, and nothing is sent anywhere unless he adds a key and
# chooses one of these voices.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

import base64
import json
import urllib.error
import urllib.request

from logHandler import log

from . import store

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"

# Tried in order when one model has no quota left.
MODELS = (
	"gemini-3.8-flash-tts",
	"gemini-3.8-flash-lite-tts",
	"gemini-3.1-flash-tts-preview",
	"gemini-2.5-pro-preview-tts",
)

VOICES = (
	"Zephyr", "Puck", "Charon", "Kore", "Fenrir", "Leda",
	"Orus", "Aoede", "Callirrhoe", "Autonoe", "Enceladus", "Iapetus", "Umbriel", "Algieba",
	"Despina", "Erinome", "Algenib", "Rasalgethi", "Laomedeia", "Achernar", "Alnilam",
	"Schedar", "Gacrux", "Pulcherrima", "Achird", "Zubenelgenubi", "Vindemiatrix",
	"Sadachbia", "Sadaltager", "Sulafat",
)

VERBATIM = (
	"Read the following transcript aloud verbatim. Generate audio only. "
	"Do not answer, translate, paraphrase, or add any words. Speak only the transcript below.\n\n"
)

KEY_SETTING = "geminiKey"


class GeminiError(Exception):
	pass


def apiKey():
	try:
		return (store.getSetting(KEY_SETTING, "") or "").strip()
	except Exception:
		return ""


def setApiKey(value):
	store.setSetting(KEY_SETTING, (value or "").strip())


def available():
	return bool(apiKey())


def status():
	if apiKey():
		return _("A Gemini key is saved. Its %d voices are in the Arabic and English voice lists.") % len(VOICES)
	return _("No Gemini key yet. The online voices stay hidden until you add one.")


def _request(model, key, voice, text):
	transcript = VERBATIM + text if model.startswith("gemini-2.5-") else text
	body = {
		"contents": [{"parts": [{"text": transcript}]}],
		"generationConfig": {
			"responseModalities": ["AUDIO"],
			"speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
		},
	}
	data = json.dumps(body).encode("utf-8")
	request = urllib.request.Request(
		ENDPOINT % model,
		data=data,
		headers={
			"Content-Type": "application/json; charset=utf-8",
			"x-goog-api-key": key,
		},
		method="POST",
	)
	with urllib.request.urlopen(request, timeout=90) as response:
		return json.load(response)


def _fromWav(data, fallbackRate=24000):
	"""Take the 16-bit mono sound out of a WAV file the service sent."""
	if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
		return data, fallbackRate
	rate = fallbackRate
	channels = 1
	bits = 16
	position = 12
	while position + 8 <= len(data):
		name = data[position:position + 4]
		size = int.from_bytes(data[position + 4:position + 8], "little")
		body = data[position + 8:position + 8 + size]
		if name == b"fmt " and len(body) >= 16:
			channels = int.from_bytes(body[2:4], "little") or 1
			rate = int.from_bytes(body[4:8], "little") or rate
			bits = int.from_bytes(body[14:16], "little") or 16
		elif name == b"data":
			if bits != 16:
				return b"", rate
			if channels <= 1:
				return body, rate
			mono = bytearray()
			step = 2 * channels
			for index in range(0, len(body) - step + 1, step):
				total = 0
				for channel in range(channels):
					total += int.from_bytes(body[index + 2 * channel:index + 2 * channel + 2], "little", signed=True)
				mono += int(total // channels).to_bytes(2, "little", signed=True)
			return bytes(mono), rate
		position += 8 + size + (size % 2)
	return b"", rate


def _parse(payload):
	try:
		parts = payload["candidates"][0]["content"]["parts"]
	except (KeyError, IndexError):
		raise GeminiError("The service did not return speech.")
	for part in parts:
		inline = part.get("inlineData")
		if not inline:
			continue
		mime = inline.get("mimeType") or ""
		rate = 24000
		if "rate=" in mime:
			try:
				rate = int(mime.split("rate=")[1].split(";")[0])
			except (IndexError, ValueError):
				pass
		pcm = base64.b64decode(inline.get("data") or "")
		if pcm[:4] == b"RIFF":
			# The newer voices answer with a complete WAV file, header and all.
			pcm, rate = _fromWav(pcm, rate)
		if pcm:
			return pcm, rate
	raise GeminiError("The service returned no audio.")


def synth(text, voiceName, rate=50):
	"""Speak text with a Gemini voice. Returns (pcm16 bytes, sampleRate)."""
	key = apiKey()
	if not key:
		raise GeminiError("Add your Gemini key in the AF TTS voices window first.")
	lastError = None
	for model in MODELS:
		try:
			payload = _request(model, key, voiceName or "Leda", text)
		except urllib.error.HTTPError as e:
			try:
				detail = e.read().decode("utf-8", "replace")[:200]
			except Exception:
				detail = ""
			lastError = "%s (%s) %s" % (model, e.code, detail)
			if e.code in (400, 401, 403, 404, 429):
				continue
			break
		except Exception as e:
			lastError = "%s %s" % (model, e)
			continue
		try:
			return _parse(payload)
		except GeminiError as e:
			lastError = str(e)
			continue
	log.debugWarning("AF TTS: Gemini failed: %s" % lastError)
	raise GeminiError("The online voice could not speak: %s" % (lastError or "unknown error"))
