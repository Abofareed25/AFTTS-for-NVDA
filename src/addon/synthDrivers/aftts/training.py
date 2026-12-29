# AF TTS for NVDA - training a voice from the user's own recordings.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# The trainer is Fasih's own (Riad Assoum, GPL-3.0), carried inside this add-on so nothing has to be
# installed beside it: it fetches a private embedded Python and its libraries on first use, runs the
# training as a separate process so NVDA never blocks, and hands the finished voice to the same import
# path the voice packs use. AF TTS owns the menu entry and the wording around it.

import os

from logHandler import log

HERE = os.path.dirname(os.path.abspath(__file__))
TRAINER = os.path.join(HERE, "vendor", "fasih_trainer")


def available():
	"""True when the trainer's files are in this build."""
	return os.path.isfile(os.path.join(TRAINER, "fasih_trainer.py")) and os.path.isfile(
		os.path.join(TRAINER, "job.py")
	)


def openTrainer(parent=None):
	"""Open the training window. Returns True when it opened."""
	if not available():
		return False
	try:
		import sys

		if TRAINER not in sys.path:
			sys.path.insert(0, TRAINER)
		import fasih_trainer
		import gui

		frame = parent or gui.mainFrame
		frame.prePopup()
		try:
			dialog = fasih_trainer.TrainerDialog(frame)
			dialog.Show()
		finally:
			frame.postPopup()
		return True
	except Exception:
		log.debugWarning("AF TTS: the training window could not be opened", exc_info=True)
		return False
