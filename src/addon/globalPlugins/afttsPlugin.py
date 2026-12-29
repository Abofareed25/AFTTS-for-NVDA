# AF TTS for NVDA - the Tools menu: one submenu with everything the add-on adds.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

import globalPluginHandler
import gui
import ui
import wx
from logHandler import log
from scriptHandler import script


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	scriptCategory = "AF TTS"

	def __init__(self):
		super().__init__()
		self._menu = None
		self._items = []
		try:
			toolsMenu = gui.mainFrame.sysTrayIcon.toolsMenu
			self._menu = wx.Menu()
			self._add(self._menu, _("&Download and Manage Voices..."), self._openVoices)
			self._add(self._menu, _("&Gemini online voice..."), self._openGemini)
			self._add(self._menu, _("&Import a voice pack..."), self._importPack)
			self._add(self._menu, _("&Export a voice..."), self._exportVoice)
			self._add(self._menu, _("&Train a voice..."), self._trainVoice)
			self._menu.AppendSeparator()
			self._add(self._menu, _("&Voices in other programs (SAPI 5)..."), self._openSapi)
			toolsMenu.AppendSubMenu(self._menu, _("AF &TTS"))
		except Exception:
			log.debugWarning("AF TTS: could not add the Tools submenu", exc_info=True)

	def _add(self, menu, label, handler):
		item = menu.Append(wx.ID_ANY, label)
		gui.mainFrame.sysTrayIcon.Bind(wx.EVT_MENU, handler, item)
		self._items.append(item)
		return item

	def _openVoices(self, event=None):
		self._open("voices")

	def _openGemini(self, event=None):
		self._open("gemini")

	def _importPack(self, event=None):
		from synthDrivers.aftts import rhvoice
		from synthDrivers.aftts import ui as afttsUi

		try:
			with wx.FileDialog(
				gui.mainFrame,
				_("Import a voice pack"),
				wildcard=_("Voice packs (*.zip)|*.zip"),
				style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
			) as dialog:
				if dialog.ShowModal() != wx.ID_OK:
					return
				path = dialog.GetPath()
			name = rhvoice.importPack(path)
			afttsUi._refreshDriver()
			ui.message(_("%s was imported. It is in the voice list now.") % name)
		except Exception as error:
			log.exception("AF TTS: the voice pack could not be imported")
			ui.message(str(error))

	def _trainVoice(self, event=None):
		from synthDrivers.aftts import training

		if not training.openTrainer(gui.mainFrame):
			ui.message(_("The training window could not be opened."))

	def _exportVoice(self, event=None):
		from synthDrivers.aftts import catalog, rhvoice, store
		from synthDrivers.aftts import ui as afttsUi

		try:
			items = [
				(voice.key, "%s - %s" % (voice.name, voice.engineName))
				for voice in store.installedVoices()
				if not voice.isPack and voice.kind not in store.EXTRA_KINDS
			]
			items += [("r:" + name, "%s - %s" % (name, _("Fasih (RHVoice)"))) for name in rhvoice.imported()]
			if not items:
				ui.message(_("There is no voice to save yet."))
				return
			keys = afttsUi.chooseMany(
				gui.mainFrame,
				_("Export a voice"),
				_("Choose the voice to save as a zip file, so you can keep it or move it to another computer."),
				items,
				_("&Export"),
			)
			if not keys:
				return
			key = keys[0]
			voice = catalog.get(key) if not key.startswith("r:") else None
			name = key[2:] if key.startswith("r:") else (voice.name if voice is not None else key)
			with wx.FileDialog(
				gui.mainFrame,
				_("Save the voice as"),
				defaultFile="%s.zip" % name,
				wildcard=_("Zip files (*.zip)|*.zip"),
				style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
			) as dialog:
				if dialog.ShowModal() != wx.ID_OK:
					return
				path = dialog.GetPath()
			if key.startswith("r:"):
				rhvoice.exportVoice(key[2:], path)
			else:
				store.exportVoice(voice, path)
			ui.message(_("%s was saved.") % name)
		except Exception as error:
			log.exception("AF TTS: the voice could not be saved")
			ui.message(str(error))

	def _open(self, page="voices"):
		try:
			from synthDrivers.aftts import ui as afttsUi

			afttsUi.openDialog(page)
		except Exception:
			log.exception("AF TTS: the window could not be opened")
			ui.message(_("AF TTS could not open its window. The log has the details."))

	def _openSapi(self, event=None):
		try:
			from synthDrivers.aftts import ui as afttsUi

			afttsUi.openSapiDialog(gui.mainFrame)
		except Exception:
			log.exception("AF TTS: the SAPI 5 window could not be opened")
			ui.message(_("AF TTS could not open that window. The log has the details."))

	@script(
		description="Opens the AF TTS voices window: download and manage voices",
		category="AF TTS",
	)
	def script_openVoices(self, gesture):
		self._open("voices")

	def terminate(self):
		try:
			if self._menu is not None:
				for item in self._items:
					try:
						gui.mainFrame.sysTrayIcon.Unbind(wx.EVT_MENU, id=item.GetId())
					except Exception:
						pass
				self._menu.Destroy()
				self._menu = None
				self._items = []
		except Exception:
			log.debugWarning("AF TTS: could not remove the Tools submenu", exc_info=True)
		super().terminate()
