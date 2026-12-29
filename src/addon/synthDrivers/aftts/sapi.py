# AF TTS for NVDA - using the AF TTS voices from other Windows programs.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# Other programs reach speech on Windows through SAPI 5. A SAPI 5 voice is a COM
# object that the program loads into itself, so a voice of ours can only appear
# there through a small Windows component (a 32-bit and a 64-bit library that
# implements the SAPI 5 speech-engine interface and hands the text to AF TTS).
# That component is not part of this build: it has to be compiled and tried on
# Windows itself. Everything else here is ready for it: the two menu commands,
# the list of voices to expose, and the registry entries SAPI 5 reads.
#
# Without the component the commands say so plainly instead of writing registry
# entries that would leave a broken voice in every program's voice list.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

import os

from logHandler import log

from . import paths

TOKEN_ROOT = r"Software\Microsoft\Speech\Voices\Tokens"
TOKEN_PREFIX = "AFTTS."


class SapiError(Exception):
	pass


def bridgePath():
	return os.path.join(paths.vendorDir(), "sapi", "aftts_sapi.dll")


def available():
	"""True when the Windows component that SAPI 5 needs is in this build."""
	return os.path.isfile(bridgePath())


def _winreg():
	try:
		import winreg

		return winreg
	except ImportError:
		return None


def installed():
	"""The AF TTS voices currently offered to other programs, by token name."""
	winreg = _winreg()
	if winreg is None:
		return []
	names = []
	try:
		with winreg.OpenKey(winreg.HKEY_CURRENT_USER, TOKEN_ROOT) as root:
			index = 0
			while True:
				try:
					name = winreg.EnumKey(root, index)
				except OSError:
					break
				index += 1
				if name.startswith(TOKEN_PREFIX):
					names.append(name)
	except OSError:
		return []
	return names


def installedEntries():
	"""The AF TTS voices offered to other programs: token, the name those programs show, and the voice key."""
	winreg = _winreg()
	if winreg is None:
		return []
	entries = []
	for token in installed():
		name = token
		voiceKey = token[len(TOKEN_PREFIX) :]
		try:
			with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "%s\\%s" % (TOKEN_ROOT, token)) as key:
				try:
					name = winreg.QueryValueEx(key, "")[0] or name
				except OSError:
					pass
				try:
					voiceKey = winreg.QueryValueEx(key, "AFTTSVoice")[0] or voiceKey
				except OSError:
					pass
		except OSError:
			pass
		entries.append({"token": token, "name": name, "key": voiceKey})
	return entries


BRIDGE_CLSID = "{B6C2E4A1-7F3D-4A6E-9B21-0AF7EE510001}"


def clsidForBridge():
	"""The class id of the Windows component that speaks for these voices."""
	return BRIDGE_CLSID


def _languageAttribute(lang):
	if lang == "ar":
		return "Language=409"
	if lang == "en":
		return "Language=409"
	return "Language=409"


def _writeToken(winreg, voiceKey, name, lang, clsid):
	token = TOKEN_PREFIX + voiceKey
	with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, "%s\\%s" % (TOKEN_ROOT, token), 0, winreg.KEY_WRITE) as key:
		winreg.SetValueEx(key, "", 0, winreg.REG_SZ, name)
		winreg.SetValueEx(key, "CLSID", 0, winreg.REG_SZ, clsid)
		winreg.SetValueEx(key, "AFTTSVoice", 0, winreg.REG_SZ, voiceKey)
	with winreg.CreateKeyEx(
		winreg.HKEY_CURRENT_USER, "%s\\%s\\Attributes" % (TOKEN_ROOT, token), 0, winreg.KEY_WRITE
	) as attrs:
		winreg.SetValueEx(attrs, "Name", 0, winreg.REG_SZ, name)
		winreg.SetValueEx(attrs, "Vendor", 0, winreg.REG_SZ, "AF TTS")
		winreg.SetValueEx(attrs, "Language", 0, winreg.REG_DWORD, 409)
		winreg.SetValueEx(attrs, "Gender", 0, winreg.REG_SZ, "Neutral")
		winreg.SetValueEx(attrs, "Age", 0, winreg.REG_SZ, "Adult")
		winreg.SetValueEx(attrs, "DataVersion", 0, winreg.REG_SZ, "1.0")
	return token


def copyVoices(voices, clsid):
	"""Offer these AF TTS voices to other programs. Needs the Windows component."""
	if not available():
		raise SapiError(
			_("The Windows component that lets other programs use these voices is not part of this build yet, "
			"so nothing was added. NVDA itself uses the voices without it.")
		)
	winreg = _winreg()
	if winreg is None:
		raise SapiError(_("This can only be done on Windows."))
	written = []
	for voice in voices:
		name = "%s (AF TTS)" % voice.name
		written.append(_writeToken(winreg, voice.key, name, voice.lang, clsid))
	log.info("AF TTS: offered %d voices to other programs" % len(written))
	return written


def removeVoices(tokens=None):
	"""Take the AF TTS voices back out of the other programs' voice lists.

	With no argument every AF TTS voice goes; with a list of tokens only those.
	"""
	winreg = _winreg()
	if winreg is None:
		raise SapiError(_("This can only be done on Windows."))
	removed = 0
	for token in installed() if tokens is None else tokens:
		try:
			with winreg.OpenKey(winreg.HKEY_CURRENT_USER, TOKEN_ROOT, 0, winreg.KEY_ALL_ACCESS) as root:
				winreg.DeleteKey(root, token + "\\Attributes")
				winreg.DeleteKey(root, token)
				removed += 1
		except OSError:
			log.debugWarning("AF TTS: could not remove the token %s" % token, exc_info=True)
	log.info("AF TTS: removed %d voices from other programs" % removed)
	return removed


def offeredKeys(entries=None):
	"""The voice keys currently offered to other programs."""
	if entries is None:
		entries = installedEntries()
	return {entry["key"] for entry in entries}


def tokensFor(keys, entries=None):
	"""The registry token of each offered voice among these voice keys."""
	if entries is None:
		entries = installedEntries()
	byKey = {entry["key"]: entry["token"] for entry in entries}
	return [byKey[key] for key in keys if key in byKey]


def voiceRows(voices, entries=None):
	"""Each voice with the registry token it already has in other programs, or None."""
	if entries is None:
		entries = installedEntries()
	byKey = {entry["key"]: entry["token"] for entry in entries}
	return [
		{"kind": "voice", "key": voice.key, "voice": voice, "token": byKey.get(voice.key)}
		for voice in voices
	]


def plan(rows, checkedKeys):
	"""From the ticked rows: what Add and Remove would do."""
	checked = set(checkedKeys)
	result = {"add": [], "remove": [], "bridgeAdd": False, "bridgeRemove": False}
	for row in rows:
		if row.get("key") not in checked:
			continue
		kind = row.get("kind")
		if kind == "voice":
			if row.get("token"):
				result["remove"].append(row["token"])
			else:
				result["add"].append(row["voice"])
		elif kind == "bridge":
			if row.get("installed"):
				result["bridgeRemove"] = True
			else:
				result["bridgeAdd"] = True
	return result


def status():
	if not available():
		return (
			_("Other programs cannot use the AF TTS voices yet: the small Windows component SAPI 5 needs "
			"is not part of this build. NVDA itself is not affected.")
		)
	count = len(installed())
	if count:
		return _("%d AF TTS voices are offered to other programs.") % count
	return _("No AF TTS voice is offered to other programs yet.")


SYNTHERCEPTOR_TOKEN = "syntherceptor"
SYNTHERCEPTOR_CLSID = "{a2f5f730-cf28-4ac7-8f7f-0e69a6d10c35}"
UNINSTALL_KEY = "Software" + chr(92) + "Microsoft" + chr(92) + "Windows" + chr(92) + "CurrentVersion" + chr(92) + "Uninstall" + chr(92) + "Syntherceptor"


def nvdaBridgeInstaller():
	"""The bundled installer of the component that lets other programs speak through NVDA."""
	return os.path.join(paths.vendorDir(), "syntherceptor", "syntherceptor.exe")


def nvdaBridgeBundled():
	return os.path.isfile(nvdaBridgeInstaller())


def _openView(winreg, root, path, view):
	flags = winreg.KEY_READ
	if view == 64:
		flags |= getattr(winreg, "KEY_WOW64_64KEY", 0)
	elif view == 32:
		flags |= getattr(winreg, "KEY_WOW64_32KEY", 0)
	return winreg.OpenKey(root, path, 0, flags)


def nvdaBridgeInstalled():
	"""True when other programs can already speak through NVDA."""
	winreg = _winreg()
	if winreg is None:
		return False
	for view in (64, 32):
		try:
			with _openView(winreg, winreg.HKEY_LOCAL_MACHINE, TOKEN_ROOT + chr(92) + SYNTHERCEPTOR_TOKEN, view):
				return True
		except OSError:
			continue
	return False


def installNvdaBridge():
	"""Start the bundled installer. It asks for permission itself and finishes on its own."""
	if not nvdaBridgeBundled():
		raise SapiError(_("The component that speaks through NVDA is not part of this build."))
	if nvdaBridgeInstalled():
		return False
	try:
		os.startfile(nvdaBridgeInstaller(), "runas")
	except Exception as error:
		raise SapiError(_("The installer could not be started: %s") % error)
	return True


def removeNvdaBridge():
	"""Start the bundled component's own uninstaller."""
	winreg = _winreg()
	if winreg is None:
		raise SapiError(_("This can only be done on Windows."))
	command = None
	for view in (64, 32):
		try:
			with _openView(winreg, winreg.HKEY_LOCAL_MACHINE, UNINSTALL_KEY, view) as key:
				command = winreg.QueryValueEx(key, "UninstallString")[0]
			break
		except OSError:
			continue
	if not command:
		raise SapiError(_("The component that speaks through NVDA is not installed."))
	try:
		os.startfile(command, "runas")
	except Exception as error:
		raise SapiError(_("The uninstaller could not be started: %s") % error)
	return True


def systemVoices():
	"""The voices other programs already have: SAPI 5 tokens that are not ours."""
	winreg = _winreg()
	if winreg is None:
		return []
	found = []
	seen = set()
	roots = [
		(winreg.HKEY_LOCAL_MACHINE, 64),
		(winreg.HKEY_LOCAL_MACHINE, 32),
		(winreg.HKEY_CURRENT_USER, 0),
	]
	for root, view in roots:
		try:
			with _openView(winreg, root, TOKEN_ROOT, view) as tokens:
				index = 0
				while True:
					try:
						name = winreg.EnumKey(tokens, index)
					except OSError:
						break
					index += 1
					if name.startswith(TOKEN_PREFIX) or name == SYNTHERCEPTOR_TOKEN:
						continue
					if name.lower() in seen:
						continue
					seen.add(name.lower())
					display = name
					vendor = ""
					attrsPath = TOKEN_ROOT + chr(92) + name + chr(92) + "Attributes"
					try:
						with _openView(winreg, root, attrsPath, view) as attrs:
							try:
								display = winreg.QueryValueEx(attrs, "Name")[0] or display
							except OSError:
								pass
							try:
								vendor = winreg.QueryValueEx(attrs, "Vendor")[0] or ""
							except OSError:
								pass
					except OSError:
						pass
					found.append({"name": display, "vendor": vendor})
		except OSError:
			continue
	return found
