# AF TTS for NVDA: voice assets

This repository holds the voice files that AF TTS for NVDA downloads on request, because their
licences do not allow them to be packed inside the add-on itself.

## Meta MMS Arabic voice

`mms-ara-onnx.tar.bz2` in the [voices release](../../releases/tag/voices): Meta's MMS Arabic
text-to-speech model, converted to ONNX by this project.

- Source model: https://huggingface.co/facebook/mms-tts-ara
- Author: Meta AI (Fundamental AI Research), the MMS project
- Licence: Creative Commons Attribution-NonCommercial 4.0 International,
  https://creativecommons.org/licenses/by-nc/4.0/
- What changed: the original checkpoint was exported to ONNX with an interface the add-on can
  run, and the token table was written from the model's own vocabulary. No training was done.
- Non-commercial use only. The file is not part of the add-on package, which is GPL-3.0; the
  add-on downloads it separately and shows this attribution beside the voice.

The full notice travels inside the archive as `mms-ara/NOTICE.txt` and beside it in the release
as `mms-ara-NOTICE.txt`.
