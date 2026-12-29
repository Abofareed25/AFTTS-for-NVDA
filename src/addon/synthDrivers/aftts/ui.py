# AF TTS for NVDA - the Download voices and Manage voices window.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.

import addonHandler

try:
	addonHandler.initTranslation()
except Exception:
	import builtins

	if not hasattr(builtins, "_"):
		builtins._ = lambda message: message

import os
import threading

import wx

import gui
import synthDriverHandler
import ui
from gui import guiHelper
from logHandler import log

from . import catalog, gemini, registry, samples, sapi, store, update

DOWNLOADED = "downloaded"
OTHERS = "others"


def _currentDriver():
	try:
		driver = synthDriverHandler.getSynth()
	except Exception:
		return None
	if driver is not None and getattr(driver, "name", "") == "aftts":
		return driver
	return None


def _refreshDriver():
	driver = _currentDriver()
	if driver is not None:
		try:
			driver._registry.refresh()
			driver._availableVoices = driver._get_availableVoices()
		except Exception:
			log.debugWarning("AF TTS: could not refresh the voice list", exc_info=True)


def _applyDirection(window):
	"""Right-to-left layout when NVDA itself is running in Arabic."""
	try:
		import languageHandler

		direction = getattr(wx, "Layout_RightToLeft", None)
		if direction is not None and (languageHandler.getLanguage() or "").lower().startswith("ar"):
			window.SetLayoutDirection(direction)
	except Exception:
		log.debugWarning("AF TTS: could not set the reading direction", exc_info=True)


class BuiltInVoice:
	"""A voice NVDA already has: listed so it can be heard and filtered, but there is nothing to download."""

	builtin = True

	def __init__(self, target):
		self.target = target
		self.key = target.key
		self.name = target.displayName
		self.lang = target.root
		self.engineName = target.engineName
		self.mb = 0
		self.quality = ""
		self.speakers = 1
		self.note = (
			_("This voice comes with the add-on, so there is nothing to download.")
			if getattr(target, "kind", "") == "rhvoice"
			else _("This voice comes with NVDA or with a synthesizer already on this computer, so there is nothing to download.")
		)
		self.license = ""


def _fillList(listBox, labels):
	"""Put the labels in a check list, falling back to one by one if the control refuses a bulk set."""
	try:
		listBox.Set(labels)
	except Exception:
		listBox.Clear()
		for label in labels:
			listBox.Append(label)


def _rowText(voice):
	if getattr(voice, "builtin", False):
		return " - ".join([voice.name, voice.engineName, catalog.langName(voice.lang), _("already available")])
	parts = [voice.name, voice.engineName, catalog.langName(voice.lang), store.humanSize(voice.mb)]
	if store.isInstalled(voice):
		parts.append(_("downloaded"))
	return " - ".join(parts)



class GeminiPage(wx.Panel):
	"""The online Gemini voice: the key, where to get one, and a test."""

	def __init__(self, parent, dialog):
		super().__init__(parent)
		self.dialog = dialog
		mainSizer = wx.BoxSizer(wx.VERTICAL)
		sHelper = guiHelper.BoxSizerHelper(self, sizer=mainSizer)
		intro = wx.StaticText(
			self,
			label=(
				_("Gemini speaks online with your own Google AI Studio key. Add the key here and its 30 voices "
				"appear in the Arabic and English voice lists. Nothing is sent to Google unless you choose one "
				"of those voices.")
			),
		)
		intro.Wrap(620)
		sHelper.addItem(intro)
		self.keyCtrl = sHelper.addLabeledControl(_("Gemini &key:"), wx.TextCtrl, style=wx.TE_PASSWORD)
		self.keyCtrl.SetName(_("Gemini key"))
		buttons = wx.BoxSizer(wx.HORIZONTAL)
		self.saveButton = wx.Button(self, label=_("&Save key"))
		self.helpButton = wx.Button(self, label=_("&Get a key"))
		self.testButton = wx.Button(self, label=_("&Test the voice"))
		buttons.Add(self.saveButton, 0, wx.RIGHT, 6)
		buttons.Add(self.helpButton, 0, wx.RIGHT, 6)
		buttons.Add(self.testButton, 0)
		sHelper.addItem(buttons)
		self.status = wx.StaticText(self, label="")
		sHelper.addItem(self.status)
		self.SetSizerAndFit(mainSizer)
		self.saveButton.Bind(wx.EVT_BUTTON, self.onSave)
		self.helpButton.Bind(wx.EVT_BUTTON, self.onHelp)
		self.testButton.Bind(wx.EVT_BUTTON, self.onTest)

	def refresh(self):
		try:
			self.keyCtrl.SetValue(gemini.apiKey())
		except Exception:
			pass
		self.status.SetLabel(gemini.status())

	def onSave(self, event):
		gemini.setApiKey(self.keyCtrl.GetValue())
		if gemini.apiKey():
			message = _("The Gemini key is saved. Its voices are in the voice lists now.")
		else:
			message = _("The Gemini key was cleared.")
		self.status.SetLabel(message)
		ui.message(message)
		self.dialog.voicesChanged()

	def onHelp(self, event):
		url = "https://aistudio.google.com/apikey"
		try:
			import webbrowser

			webbrowser.open(url)
			message = _("Opening the Gemini key page. Create a key, copy it, and paste it here.")
		except Exception:
			message = _("Open %s in your browser to create a key.") % url
		self.status.SetLabel(message)
		ui.message(message)

	def onTest(self, event):
		gemini.setApiKey(self.keyCtrl.GetValue())
		if not gemini.apiKey():
			ui.message(_("Add a key first."))
			return
		ui.message(_("Testing the online voice, one moment."))
		try:
			pcm, rate = gemini.synth("Hello, this is the Gemini voice in AF TTS.", "Leda", 50)
			from . import audio

			audio.Speaker().playPcm16(pcm, rate)
			self.status.SetLabel(_("The online voice works."))
		except Exception as e:
			self.status.SetLabel(str(e))
			ui.message(str(e))


class VoicesDialog(wx.Dialog):
	def __init__(self, parent):
		super().__init__(
			parent,
			title="AF TTS",
			style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
		)
		self.registry = registry.Registry()
		_applyDirection(self)
		mainSizer = wx.BoxSizer(wx.VERTICAL)
		sHelper = guiHelper.BoxSizerHelper(self, sizer=mainSizer)
		self.notebook = wx.Notebook(self)
		self.downloadPage = DownloadPage(self.notebook, self)
		self.managePage = ManagePage(self.notebook, self)
		self.geminiPage = GeminiPage(self.notebook, self)
		self.notebook.AddPage(self.downloadPage, _("Download voices"))
		self.notebook.AddPage(self.managePage, _("Manage voices"))
		self.notebook.AddPage(self.geminiPage, _("Gemini online voice"))
		sHelper.addItem(self.notebook, proportion=1, flag=wx.EXPAND)
		buttonSizer = self.CreateButtonSizer(wx.CLOSE)
		if buttonSizer is not None:
			sHelper.addDialogDismissButtons(buttonSizer)
		self.SetSizerAndFit(mainSizer)
		self.SetMinSize((700, 560))
		self.CentreOnParent()
		self.downloadPage.refresh()
		self.managePage.refresh()
		self.geminiPage.refresh()
		self.notebook.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self._onPageChanged)

	def _onPageChanged(self, event):
		page = self.notebook.GetCurrentPage()
		if page is self.downloadPage:
			self.downloadPage.refresh()
		elif page is self.managePage:
			self.managePage.refresh()
		else:
			self.geminiPage.refresh()
		event.Skip()

	def voicesChanged(self):
		_refreshDriver()
		self.downloadPage.refresh()
		self.managePage.refresh()
		self.geminiPage.refresh()


class DownloadPage(wx.Panel):
	def __init__(self, parent, dialog):
		super().__init__(parent)
		self.dialog = dialog
		self._rows = []
		self._busy = False
		self._cancel = None
		mainSizer = wx.BoxSizer(wx.VERTICAL)
		sHelper = guiHelper.BoxSizerHelper(self, sizer=mainSizer)

		self.search = sHelper.addLabeledControl(_("&Search for a voice:"), wx.TextCtrl, style=wx.TE_PROCESS_ENTER)
		self.search.SetName(_("Search for a voice"))

		filtersSizer = wx.BoxSizer(wx.HORIZONTAL)
		self.engineChoice = wx.Choice(self, choices=[_("All engines")])
		self.engineChoice.SetName(_("Engine"))
		self.engineLabel = wx.StaticText(self, label=_("&Engine:"))
		filtersSizer.Add(self.engineLabel, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
		filtersSizer.Add(self.engineChoice, 1, wx.RIGHT, 8)

		self.langChoice = wx.Choice(self, choices=[_("All languages")])
		self.langChoice.SetName(_("Language"))
		filtersSizer.Add(wx.StaticText(self, label=_("&Language:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
		filtersSizer.Add(self.langChoice, 1, wx.RIGHT, 8)

		self.qualityChoice = wx.Choice(self, choices=[_("All qualities")])
		self.qualityChoice.SetName(_("Quality"))
		filtersSizer.Add(wx.StaticText(self, label=_("&Quality:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
		filtersSizer.Add(self.qualityChoice, 1)
		sHelper.addItem(filtersSizer, flag=wx.EXPAND)

		# A checked list: Space checks or unchecks the voice under the focus, and Download and
		# Listen then act on everything checked, as they do in Fasih itself.
		self.listBox = wx.CheckListBox(self, style=wx.LB_SINGLE)
		self.listBox.SetName(_("Voices you can download"))
		sHelper.addItem(self.listBox, proportion=1, flag=wx.EXPAND)

		self.detail = wx.TextCtrl(
			self,
			style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL | wx.BORDER_SIMPLE,
			size=(-1, 90),
		)
		self.detail.SetName(_("About this voice"))
		sHelper.addItem(self.detail, flag=wx.EXPAND)

		buttons = wx.BoxSizer(wx.HORIZONTAL)
		self.listenButton = wx.Button(self, label=_("&Listen to this voice"))
		self.downloadButton = wx.Button(self, label=_("&Download"))
		self.cancelButton = wx.Button(self, label=_("Cancel &download"))
		self.cancelButton.Disable()
		self.selectAllButton = wx.Button(self, label=_("Select &All"))
		self.selectNoneButton = wx.Button(self, label=_("Select &none"))
		buttons.Add(self.listenButton, 0, wx.RIGHT, 6)
		buttons.Add(self.downloadButton, 0, wx.RIGHT, 6)
		buttons.Add(self.cancelButton, 0, wx.RIGHT, 6)
		buttons.Add(self.selectAllButton, 0, wx.RIGHT, 6)
		buttons.Add(self.selectNoneButton, 0)
		sHelper.addItem(buttons)

		self.gauge = wx.Gauge(self, range=100)
		self.gauge.SetName(_("Download progress"))
		sHelper.addItem(self.gauge, flag=wx.EXPAND)
		self.status = wx.StaticText(self, label="")
		sHelper.addItem(self.status)

		self.SetSizerAndFit(mainSizer)
		self.search.Bind(wx.EVT_TEXT, self.onFilter)
		self.engineChoice.Bind(wx.EVT_CHOICE, self.onFilter)
		self.langChoice.Bind(wx.EVT_CHOICE, self.onFilter)
		self.qualityChoice.Bind(wx.EVT_CHOICE, self.onFilter)
		self.listBox.Bind(wx.EVT_LISTBOX, self.onSelect)
		self.listenButton.Bind(wx.EVT_BUTTON, self.onListen)
		self.downloadButton.Bind(wx.EVT_BUTTON, self.onDownload)
		self.cancelButton.Bind(wx.EVT_BUTTON, self.onCancel)
		self.selectAllButton.Bind(wx.EVT_BUTTON, lambda event: self._checkAll(True))
		self.selectNoneButton.Bind(wx.EVT_BUTTON, lambda event: self._checkAll(False))


	def refresh(self):
		update.maybeUpdateInBackground(onDone=lambda: wx.CallAfter(self.refresh))
		engines = [_("All engines")] + catalog.enginesFor()
		languages = [_("All languages"), _("Arabic"), _("English")]
		try:
			self._builtins = self._builtInVoices()
		except Exception:
			self._builtins = []
		qualities = [_("All qualities")] + [_(q.capitalize()) for q in catalog.qualities()]
		current = self.engineChoice.GetSelection()
		self.engineChoice.Set(engines)
		self.engineChoice.SetSelection(current if current >= 0 else 0)
		current = self.langChoice.GetSelection()
		self.langChoice.Set(languages)
		self.langChoice.SetSelection(current if current >= 0 else 0)
		current = self.qualityChoice.GetSelection()
		self.qualityChoice.Set(qualities)
		self.qualityChoice.SetSelection(current if current >= 0 else 0)
		self.applyFilter()

	def _builtInVoices(self):
		out = []
		for target in self.dialog.registry.targets().values():
			if target.kind == "nvda":
				out.append(BuiltInVoice(target))
		return out

	def _filters(self):
		engineIndex = self.engineChoice.GetSelection()
		engine = None
		if engineIndex > 0:
			engine = catalog.enginesFor()[engineIndex - 1]
		langIndex = self.langChoice.GetSelection()
		lang = None
		if langIndex == 1:
			lang = "ar"
		elif langIndex == 2:
			lang = "en"
		qualityIndex = self.qualityChoice.GetSelection()
		quality = None
		if qualityIndex > 0:
			quality = catalog.qualities()[qualityIndex - 1]
		return engine, lang, quality

	def applyFilter(self):
		text = self.search.GetValue().strip().lower()
		engine, lang, quality = self._filters()
		self._rows = []
		candidates = list(catalog.VOICES) + list(getattr(self, "_builtins", None) or [])
		for voice in candidates:
			if engine and voice.engineName != engine:
				continue
			if lang and voice.lang != lang:
				continue
			if quality and voice.quality != quality:
				continue
			if text:
				haystack = " ".join(
					(voice.name, voice.engineName, catalog.langName(voice.lang), voice.quality, voice.note)
				).lower()
				if text not in haystack:
					continue
			self._rows.append(voice)
		_fillList(self.listBox, [_rowText(v) for v in self._rows])
		if self._rows:
			self.listBox.SetSelection(0)
		self.onSelect(None)

	def _selected(self):
		index = self.listBox.GetSelection()
		if index < 0 or index >= len(self._rows):
			return None
		return self._rows[index]

	def onFilter(self, event):
		self.applyFilter()

	def onSelect(self, event):
		voice = self._selected()
		if voice is None:
			self.detail.SetValue("")
			self.downloadButton.Disable()
			self.listenButton.Disable()
			return
		if getattr(voice, "builtin", False):
			self.detail.SetValue("%s. %s. %s" % (voice.name, voice.engineName, voice.note))
			self.listenButton.Enable()
			self.downloadButton.Disable()
			return
		state = "Downloaded." if store.isInstalled(voice) else "Not downloaded yet, %s." % store.humanSize(voice.mb)
		self.detail.SetValue(
			"%s. %s. %s. %s License: %s"
			% (voice.name, voice.engineName, catalog.langName(voice.lang), state, voice.license)
			+ (" " + voice.note if voice.note else "")
		)
		self.listenButton.Enable()
		self.downloadButton.Enable(not store.isInstalled(voice) and not self._busy)

	def onListen(self, event):
		voice = self._selected()
		if voice is None:
			return
		if getattr(voice, "builtin", False):
			message = samples.play(voice.target, self.dialog.registry)
			self.status.SetLabel(message)
			ui.message(message)
			return
		target = registry.Target("n:" + voice.key, "neural", voice.name, voice.lang, voice=voice)
		message = samples.play(target, self.dialog.registry)
		self.status.SetLabel(message)
		ui.message(message)

	def _checkAll(self, state):
		for index in range(self.listBox.GetCount()):
			self.listBox.Check(index, state)
		if state:
			ui.message(_("%d voices are checked.") % self.listBox.GetCount())
		else:
			ui.message(_("No voice is checked."))

	def _checkedVoices(self):
		out = []
		for index in range(self.listBox.GetCount()):
			if not self.listBox.IsChecked(index) or index >= len(self._rows):
				continue
			voice = self._rows[index]
			if getattr(voice, "builtin", False) or store.isInstalled(voice):
				continue
			out.append(voice)
		return out

	def onDownload(self, event):
		voice = self._selected()
		voices = self._checkedVoices()
		if not voices:
			if voice is None or self._busy:
				return
			if getattr(voice, "builtin", False):
				ui.message(_("That voice is already on this computer; there is nothing to download."))
				return
			voices = [voice]
		if self._busy:
			return
		self._busy = True
		self._cancel = threading.Event()
		self.downloadButton.Disable()
		self.cancelButton.Enable()
		self.gauge.SetValue(0)
		if len(voices) == 1:
			message = _("Downloading %s, %s.") % (voices[0].name, store.humanSize(voices[0].mb))
		else:
			message = _("Downloading %d voices.") % len(voices)
		self.status.SetLabel(message)
		ui.message(message)

		def worker():
			done, failed = [], []
			for one in voices:
				if self._cancel is not None and self._cancel.is_set():
					break
				try:
					store.install(one, progress=self._progress, cancel=self._cancel)
				except store.Cancelled:
					break
				except Exception as e:
					failed.append((one, str(e)))
				else:
					done.append(one)
			wx.CallAfter(self._doneMany, done, failed)

		threading.Thread(target=worker, name="AF TTS download", daemon=True).start()

	def _progress(self, done, total):
		wx.CallAfter(self._setProgress, done, total)

	def _setProgress(self, done, total):
		if total:
			self.gauge.SetValue(int(done * 100 / total))
		else:
			self.gauge.Pulse()

	def onCancel(self, event):
		if self._cancel is not None:
			self._cancel.set()
			self.status.SetLabel(_("Cancelling the download."))
			ui.message(_("Cancelling the download."))

	def _doneMany(self, done, failed):
		self._busy = False
		self._cancel = None
		self.cancelButton.Disable()
		self.gauge.SetValue(0)
		for voice in done:
			target = registry.Target("n:" + voice.key, "neural", voice.name, voice.lang, voice=voice)
			threading.Thread(
				target=lambda t=target: samples.ensureSample(t, self.dialog.registry),
				name="AF TTS sample",
				daemon=True,
			).start()
		if len(done) + len(failed) == 1 and done:
			message = _("%s is ready. It is in the voice list now.") % done[0].name
		elif done and failed:
			message = _("%d voices are ready. %d could not be downloaded.") % (len(done), len(failed))
		elif done:
			message = _("%d voices are ready. They are in the voice list now.") % len(done)
		elif failed:
			message = _("The download failed: %s") % (failed[0][1] or "unknown error")
		else:
			message = _("The download was cancelled.")
		self.status.SetLabel(message)
		ui.message(message)
		self.dialog.voicesChanged()

	def _done(self, voice, state, error):
		self._busy = False
		self._cancel = None
		self.cancelButton.Disable()
		self.gauge.SetValue(0)
		if state == "done":
			message = _("%s is ready. It is in the voice list now.") % voice.name
			target = registry.Target("n:" + voice.key, "neural", voice.name, voice.lang, voice=voice)
			threading.Thread(
				target=lambda: samples.ensureSample(target, self.dialog.registry),
				name="AF TTS sample",
				daemon=True,
			).start()
		elif state == "cancelled":
			message = _("The download was cancelled.")
		else:
			message = _("The download failed: %s") % (error or "unknown error")
		self.status.SetLabel(message)
		ui.message(message)
		self.dialog.voicesChanged()


class ManagePage(wx.Panel):
	def __init__(self, parent, dialog):
		super().__init__(parent)
		self.dialog = dialog
		self._rows = []
		_applyDirection(self)
		mainSizer = wx.BoxSizer(wx.VERTICAL)
		sHelper = guiHelper.BoxSizerHelper(self, sizer=mainSizer)

		viewSizer = wx.BoxSizer(wx.HORIZONTAL)
		self.viewChoice = wx.Choice(
			self, choices=[_("Downloaded voices"), _("Voices of other synthesizers in NVDA")]
		)
		self.viewChoice.SetName(_("Which voices to show"))
		self.viewChoice.SetSelection(0)
		viewSizer.Add(wx.StaticText(self, label=_("&Show:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
		viewSizer.Add(self.viewChoice, 1)
		sHelper.addItem(viewSizer, flag=wx.EXPAND)

		self.search = sHelper.addLabeledControl(_("&Search:"), wx.TextCtrl)
		self.search.SetName(_("Search"))

		self.listBox = wx.CheckListBox(self, style=wx.LB_SINGLE)
		self.listBox.SetName(_("Voices"))
		sHelper.addItem(self.listBox, proportion=1, flag=wx.EXPAND)

		self.detail = wx.TextCtrl(
			self,
			style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL | wx.BORDER_SIMPLE,
			size=(-1, 90),
		)
		self.detail.SetName(_("About this voice"))
		sHelper.addItem(self.detail, flag=wx.EXPAND)

		buttons = wx.BoxSizer(wx.HORIZONTAL)
		self.listenButton = wx.Button(self, label=_("&Listen to this voice"))
		self.removeButton = wx.Button(self, label=_("&Remove"))
		self.openButton = wx.Button(self, label=_("Open the &voices folder"))
		self.selectAllButton = wx.Button(self, label=_("Select &All"))
		self.selectNoneButton = wx.Button(self, label=_("Select &none"))
		buttons.Add(self.listenButton, 0, wx.RIGHT, 6)
		buttons.Add(self.removeButton, 0, wx.RIGHT, 6)
		buttons.Add(self.openButton, 0, wx.RIGHT, 6)
		buttons.Add(self.selectAllButton, 0, wx.RIGHT, 6)
		buttons.Add(self.selectNoneButton, 0)
		sHelper.addItem(buttons)

		speakerSizer = wx.BoxSizer(wx.HORIZONTAL)
		self.speakerLabel = wx.StaticText(self, label=_("&Speaker number:"))
		self.speakerCtrl = wx.SpinCtrl(self, min=0, max=0, initial=0)
		self.speakerCtrl.SetName(_("Speaker number"))
		speakerSizer.Add(self.speakerLabel, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
		speakerSizer.Add(self.speakerCtrl, 0)
		sHelper.addItem(speakerSizer)

		self.status = wx.StaticText(self, label="")
		sHelper.addItem(self.status)

		self.SetSizerAndFit(mainSizer)
		self.viewChoice.Bind(wx.EVT_CHOICE, self.onView)
		self.search.Bind(wx.EVT_TEXT, self.onView)
		self.listBox.Bind(wx.EVT_LISTBOX, self.onSelect)
		self.listenButton.Bind(wx.EVT_BUTTON, self.onListen)
		self.removeButton.Bind(wx.EVT_BUTTON, self.onRemove)
		self.openButton.Bind(wx.EVT_BUTTON, self.onOpen)
		self.speakerCtrl.Bind(wx.EVT_SPINCTRL, self.onSpeaker)
		self.selectAllButton.Bind(wx.EVT_BUTTON, lambda event: self._checkAll(True))
		self.selectNoneButton.Bind(wx.EVT_BUTTON, lambda event: self._checkAll(False))

	def _view(self):
		return OTHERS if self.viewChoice.GetSelection() == 1 else DOWNLOADED

	def refresh(self):
		text = self.search.GetValue().strip().lower()
		self._rows = []
		if self._view() == DOWNLOADED:
			for voice in catalog.VOICES:
				if not store.isInstalled(voice):
					continue
				if text and text not in _rowText(voice).lower():
					continue
				self._rows.append(("voice", voice))
		else:
			for key, target in self.dialog.registry.targets().items():
				if target.kind != "nvda":
					continue
				label = _("%s - %s") % (target.displayName, catalog.langName(target.root))
				if text and text not in label.lower():
					continue
				self._rows.append(("target", target))
		labels = []
		for kind, item in self._rows:
			if kind == "voice":
				labels.append(_rowText(item) + " - " + store.humanSize(store.installedSize(item) / (1024 * 1024)))
			else:
				labels.append("%s - %s" % (item.displayName, catalog.langName(item.root)))
		_fillList(self.listBox, labels)
		if labels:
			self.listBox.SetSelection(0)
		self.onSelect(None)

	def onView(self, event):
		self.refresh()

	def _selected(self):
		index = self.listBox.GetSelection()
		if index < 0 or index >= len(self._rows):
			return None, None
		return self._rows[index]

	def onSelect(self, event):
		kind, item = self._selected()
		if item is None:
			self.detail.SetValue("")
			self.listenButton.Disable()
			self.removeButton.Disable()
			self.speakerLabel.Hide()
			self.speakerCtrl.Hide()
			return
		self.listenButton.Enable()
		self.removeButton.Enable(kind == "voice")
		if kind == "voice":
			self.detail.SetValue(
				"%s. %s. %s. %s License: %s"
				% (item.name, item.engineName, catalog.langName(item.lang), item.note or "", item.license)
			)
			speakers = max(1, item.speakers)
			if speakers > 1:
				self.speakerLabel.Show()
				self.speakerCtrl.Show()
				self.speakerCtrl.SetRange(0, speakers - 1)
				self.speakerCtrl.SetValue(store.getSpeaker("n:" + item.key))
			else:
				self.speakerLabel.Hide()
				self.speakerCtrl.Hide()
		else:
			self.detail.SetValue("%s. %s." % (item.displayName, item.synth))
			self.speakerLabel.Hide()
			self.speakerCtrl.Hide()
		self.Layout()

	def onSpeaker(self, event):
		kind, item = self._selected()
		if kind == "voice" and item is not None:
			store.setSpeaker("n:" + item.key, self.speakerCtrl.GetValue())
			ui.message(_("Speaker %d") % (self.speakerCtrl.GetValue() + 1))

	def onListen(self, event):
		kind, item = self._selected()
		if item is None:
			return
		if kind == "voice":
			target = registry.Target("n:" + item.key, "neural", item.name, item.lang, voice=item)
		else:
			target = item
		message = samples.play(target, self.dialog.registry)
		self.status.SetLabel(message)
		ui.message(message)

	def onRemove(self, event):
		kind, item = self._selected()
		if kind != "voice" or item is None:
			return
		answer = gui.messageBox(
			_("Remove the voice %s from this computer?") % item.name,
			_("AF TTS"),
			wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
			self,
		)
		if answer != wx.YES:
			return
		chosen = self._checkedVoices() or [item]
		if len(chosen) > 1:
			answer = gui.messageBox(
				_("Remove %d voices from this computer?") % len(chosen),
				_("AF TTS"),
				wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
			)
			if answer != wx.YES:
				return
		removed = []
		for one in chosen:
			try:
				store.remove(one)
			except Exception:
				log.debugWarning("AF TTS: could not remove %s" % one.key, exc_info=True)
				continue
			removed.append(one)
		if len(removed) == 1:
			message = _("%s was removed.") % removed[0].name
		else:
			message = _("%d voices were removed.") % len(removed)
		self.status.SetLabel(message)
		ui.message(message)
		self.dialog.voicesChanged()

	def _checkAll(self, state):
		for index in range(self.listBox.GetCount()):
			self.listBox.Check(index, state)
		if state:
			ui.message(_("%d voices are checked.") % self.listBox.GetCount())
		else:
			ui.message(_("No voice is checked."))

	def _checkedVoices(self):
		out = []
		for index in range(self.listBox.GetCount()):
			if not self.listBox.IsChecked(index) or index >= len(self._rows):
				continue
			kind, item = self._rows[index]
			if kind == "voice":
				out.append(item)
		return out

	def onOpen(self, event):
		path = store.paths.voicesDir()
		try:
			os.startfile(path)
		except Exception:
			log.debugWarning("AF TTS: could not open the voices folder", exc_info=True)
			ui.message(_("The voices folder is %s") % path)


class CheckListDialog(wx.Dialog):
	"""A list where Space ticks a row, with a Select All button.

	Used wherever several voices are chosen at once. A check list is what makes
	NVDA say "checked" or "not checked" on Space without any special mode.
	"""

	def __init__(self, parent, title, prompt, items, actionLabel):
		super().__init__(parent, title=title)
		self._keys = [key for key, label in items]
		_applyDirection(self)
		mainSizer = wx.BoxSizer(wx.VERTICAL)
		sHelper = guiHelper.BoxSizerHelper(self, sizer=mainSizer)
		intro = wx.StaticText(self, label=prompt)
		intro.Wrap(620)
		sHelper.addItem(intro)
		self.listBox = wx.CheckListBox(self, choices=[label for key, label in items])
		self.listBox.SetName(title)
		self.listBox.SetMinSize((620, 320))
		sHelper.addItem(self.listBox)
		buttons = wx.BoxSizer(wx.HORIZONTAL)
		self.allButton = wx.Button(self, label=_("Select &All"))
		self.noneButton = wx.Button(self, label=_("&Clear"))
		buttons.Add(self.allButton, 0, wx.RIGHT, 6)
		buttons.Add(self.noneButton, 0)
		sHelper.addItem(buttons)
		sHelper.addDialogDismissButtons(self.CreateButtonSizer(wx.OK | wx.CANCEL))
		self.SetSizerAndFit(mainSizer)
		self.okButton = self.FindWindowById(wx.ID_OK)
		if self.okButton is not None:
			self.okButton.SetLabel(actionLabel)
			self.okButton.SetDefault()
		self.allButton.Bind(wx.EVT_BUTTON, self.onSelectAll)
		self.noneButton.Bind(wx.EVT_BUTTON, self.onClear)
		self.listBox.Bind(wx.EVT_LISTBOX_DCLICK, self.onDoubleClick)
		self.listBox.Bind(wx.EVT_CHECKLISTBOX, self.onCheck)
		if self._keys:
			self.listBox.SetSelection(0)
		self.CentreOnParent()

	def onCheck(self, event):
		index = event.GetIndex()
		if 0 <= index < len(self._keys):
			state = "checked" if self.listBox.IsChecked(index) else "not checked"
			ui.message(_("%s, %s") % (self.listBox.GetString(index), state))

	def onSelectAll(self, event):
		for index in range(self.listBox.GetCount()):
			self.listBox.Check(index, True)
		ui.message(_("All %d selected") % self.listBox.GetCount())

	def onClear(self, event):
		for index in range(self.listBox.GetCount()):
			self.listBox.Check(index, False)
		ui.message(_("None selected"))

	def onDoubleClick(self, event):
		if self.okButton is not None and self.okButton.IsEnabled():
			self.EndModal(wx.ID_OK)

	def checkedKeys(self):
		return [key for index, key in enumerate(self._keys) if self.listBox.IsChecked(index)]


def chooseMany(parent, title, prompt, items, actionLabel="&OK"):
	"""Ask for several rows at once. Returns the checked keys, or None if cancelled."""
	if not items:
		return None
	try:
		gui.mainFrame.prePopup()
		dialog = CheckListDialog(parent or gui.mainFrame, title, prompt, items, actionLabel)
		dialog.listBox.SetFocus()
		try:
			if dialog.ShowModal() != wx.ID_OK:
				return None
			keys = dialog.checkedKeys()
		finally:
			dialog.Destroy()
	finally:
		gui.mainFrame.postPopup()
	return keys


class SapiDialog(wx.Dialog):
	"""The downloaded voices, the NVDA bridge, and what other programs already have.

	Only voices he has downloaded can be added or removed here. Each row says
	where it stands, and the two buttons act on the ticked rows: Add for what is
	not in SAPI 5 yet, Remove for what is. The voices of other programs are
	listed read-only, so he can see them without AF TTS touching them.
	"""

	def __init__(self, parent):
		super().__init__(parent, title=_("AF TTS voices in other programs"))
		self._rows = []
		_applyDirection(self)
		mainSizer = wx.BoxSizer(wx.VERTICAL)
		sHelper = guiHelper.BoxSizerHelper(self, sizer=mainSizer)
		intro = wx.StaticText(
			self,
			label=_(
				"Other programs on this computer reach speech through SAPI 5. These are your downloaded AF TTS voices, "
				"then the option to speak through NVDA itself, then the voices other programs already have. "
				"Space ticks a row, then Add or Remove acts on the ticked rows."
			),
		)
		intro.Wrap(640)
		sHelper.addItem(intro)
		self.listBox = wx.CheckListBox(self)
		self.listBox.SetName(_("AF TTS voices"))
		self.listBox.SetMinSize((640, 300))
		sHelper.addItem(self.listBox)
		selectRow = wx.BoxSizer(wx.HORIZONTAL)
		self.allButton = wx.Button(self, label=_("Select &All"))
		self.noneButton = wx.Button(self, label=_("&Clear"))
		selectRow.Add(self.allButton, 0, wx.RIGHT, 6)
		selectRow.Add(self.noneButton, 0)
		sHelper.addItem(selectRow)
		actionRow = wx.BoxSizer(wx.HORIZONTAL)
		self.addButton = wx.Button(self, label=_("&Add to SAPI 5"))
		self.removeButton = wx.Button(self, label=_("&Remove from SAPI 5"))
		actionRow.Add(self.addButton, 0, wx.RIGHT, 6)
		actionRow.Add(self.removeButton, 0)
		sHelper.addItem(actionRow)
		self.status = wx.StaticText(self, label="")
		sHelper.addItem(self.status)
		sHelper.addDialogDismissButtons(self.CreateButtonSizer(wx.CLOSE))
		self.SetSizerAndFit(mainSizer)
		self.allButton.Bind(wx.EVT_BUTTON, self.onSelectAll)
		self.noneButton.Bind(wx.EVT_BUTTON, self.onClear)
		self.addButton.Bind(wx.EVT_BUTTON, self.onAdd)
		self.removeButton.Bind(wx.EVT_BUTTON, self.onRemove)
		self.listBox.Bind(wx.EVT_CHECKLISTBOX, self.onCheck)
		self.listBox.Bind(wx.EVT_LISTBOX, self.onSelect)
		self.refresh()
		self.CentreOnParent()

	def refresh(self):
		self._rows = []
		labels = []
		# A Fasih or RHVoice voice pack is spoken by the RHVoice engine itself, so it is not offered to SAPI.
		for row in sapi.voiceRows([v for v in store.installedVoices() if not v.isPack]):
			voice = row["voice"]
			where = _("in SAPI 5") if row["token"] else _("not in SAPI 5")
			labels.append("%s - %s - %s - %s" % (voice.name, voice.engineName, catalog.langName(voice.lang), where))
			self._rows.append(row)
		if sapi.nvdaBridgeBundled() or sapi.nvdaBridgeInstalled():
			installed = sapi.nvdaBridgeInstalled()
			where = _("in SAPI 5") if installed else _("not in SAPI 5")
			labels.append(
				"%s - %s"
				% (_("Speak through NVDA, with whatever voice NVDA is using, including Vocalizer and Acapela"), where)
			)
			self._rows.append({"kind": "bridge", "key": "nvda-bridge", "installed": installed})
		for index, entry in enumerate(sapi.systemVoices()):
			labels.append(
				"%s - %s - %s"
				% (
					entry["name"],
					entry.get("vendor") or _("another program"),
					_("already in SAPI 5, belongs to another program"),
				)
			)
			self._rows.append({"kind": "system", "key": "system-%d" % index})
		self.listBox.Set(labels)
		if labels:
			self.listBox.SetSelection(0)
		message = sapi.status()
		if not store.installedVoices():
			message = _("You have not downloaded a voice yet. You can still let other programs speak through NVDA.")
		self.status.SetLabel(message)
		self.status.Wrap(640)
		self.updateButtons()
		self.Layout()

	def _checkedKeys(self):
		return [
			self._rows[index]["key"]
			for index in range(min(self.listBox.GetCount(), len(self._rows)))
			if self.listBox.IsChecked(index)
		]

	def _selection(self):
		return sapi.plan(self._rows, self._checkedKeys())

	def updateButtons(self):
		plan = self._selection()
		self.addButton.Enable(bool(plan["add"]) or plan["bridgeAdd"])
		self.removeButton.Enable(bool(plan["remove"]) or plan["bridgeRemove"])

	def onCheck(self, event):
		index = event.GetIndex()
		if 0 <= index < len(self._rows):
			state = _("checked") if self.listBox.IsChecked(index) else _("not checked")
			ui.message("%s, %s" % (self.listBox.GetString(index), state))
		self.updateButtons()

	def onSelect(self, event):
		self.updateButtons()

	def onSelectAll(self, event):
		for index in range(self.listBox.GetCount()):
			self.listBox.Check(index, True)
		ui.message(_("All %d selected") % self.listBox.GetCount())
		self.updateButtons()

	def onClear(self, event):
		for index in range(self.listBox.GetCount()):
			self.listBox.Check(index, False)
		ui.message(_("None selected"))
		self.updateButtons()

	def _report(self, done, problems):
		message = " ".join(done + problems)
		self.status.SetLabel(message)
		self.status.Wrap(640)
		ui.message(message)

	def onAdd(self, event):
		plan = self._selection()
		done = []
		problems = []
		if plan["bridgeAdd"]:
			try:
				sapi.installNvdaBridge()
				done.append(_("The installer that lets other programs speak through NVDA is open. Finish it, and they will speak with your NVDA voice."))
			except Exception as error:
				log.exception("AF TTS: the NVDA bridge installer could not be started")
				problems.append(str(error))
		if plan["add"]:
			if not sapi.available():
				problems.append(sapi.status())
			else:
				try:
					sapi.copyVoices(plan["add"], sapi.clsidForBridge())
					if len(plan["add"]) == 1:
						done.append(_("%s is in the other programs' voice lists now.") % plan["add"][0].name)
					else:
						done.append(_("%d voices are in the other programs' voice lists now.") % len(plan["add"]))
				except Exception as error:
					log.exception("AF TTS: copy to SAPI failed")
					problems.append(str(error))
		if not done and not problems:
			problems.append(_("The ticked rows are already in SAPI 5."))
		self._report(done, problems)
		self.refresh()

	def onRemove(self, event):
		plan = self._selection()
		done = []
		problems = []
		if plan["bridgeRemove"]:
			try:
				sapi.removeNvdaBridge()
				done.append(_("The uninstaller for speaking through NVDA is open. Finish it to remove it."))
			except Exception as error:
				log.exception("AF TTS: the NVDA bridge uninstaller could not be started")
				problems.append(str(error))
		if plan["remove"]:
			try:
				removed = sapi.removeVoices(plan["remove"])
				if removed == 1:
					done.append(_("One voice was removed from the other programs' voice lists."))
				else:
					done.append(_("%d voices were removed from the other programs' voice lists.") % removed)
			except Exception as error:
				log.exception("AF TTS: removing from SAPI failed")
				problems.append(str(error))
		if not done and not problems:
			problems.append(_("The ticked rows are not in SAPI 5."))
		self._report(done, problems)
		self.refresh()


def openSapiDialog(parent=None):
	try:
		gui.mainFrame.prePopup()
		dialog = SapiDialog(parent or gui.mainFrame)
		dialog.listBox.SetFocus()
		dialog.ShowModal()
		dialog.Destroy()
	finally:
		gui.mainFrame.postPopup()


def openDialog(page="voices", parent=None):
	try:
		gui.mainFrame.prePopup()
		dialog = VoicesDialog(gui.mainFrame)
		if page == "gemini":
			dialog.notebook.SetSelection(2)
			dialog.geminiPage.keyCtrl.SetFocus()
		else:
			dialog.downloadPage.search.SetFocus()
		dialog.ShowModal()
		dialog.Destroy()
	finally:
		gui.mainFrame.postPopup()
