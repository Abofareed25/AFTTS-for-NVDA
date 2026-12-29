# AF TTS for NVDA

The ultimate open source TTS for NVDA — every open source TTS in one place.

**English** | [العربية](README.ar.md)

AF TTS is a speech engine for NVDA in Arabic and English. It installs as a real NVDA synthesizer, so every place NVDA speaks uses it, and it brings the open-source speech engines and their voices together behind one voice list.

**One place for the open-source engines.** Instead of installing a different add-on for every engine and every voice, you get them all behind one synthesizer: one list of voices, one set of Arabic reading rules, and the synthesizers already installed in NVDA reachable from the same place.

Made by **Abu Fareed**.

- NVDA 2026.1 and later, Windows
- Arabic and English, plus an optional online voice ([Gemini](https://ai.google.dev/gemini-api/docs/speech-generation)) if you add your own API key
- Every downloadable voice is fetched inside the add-on, one voice at a time, from the publisher that made it

## What it is for

**A screen reader user's daily voice.** Everything is built for NVDA. The voice list is one line per voice, the filters are labelled, and every action reports what it did.

**Arabic and English in one synthesizer.** Choose the Arabic voice and the English voice once. AF TTS switches between them by itself inside the same sentence, so a line that mixes both languages is read by the right voice without changing settings.

**Reading Arabic properly.** The add-on carries its own reading rules rather than handing raw text to a voice: numbers, dates, times, prices and currencies, and the Arabic vowel marks (tashkeel) from Barq, from Rawi, from a built-in rule, or from both together.

**The engines already in NVDA.** The synthesizers installed in NVDA are listed beside AF TTS's own voices, so the voice you already use is reachable from the same voice list.

**Offline by default.** After a voice is downloaded it works with no network at all. Nothing is sent anywhere unless you choose the online voice and add your own key.

## Ways to speak

- **The built-in engines**, with their voices downloaded inside the add-on from their own publishers and used offline.
- **The synthesizers already in NVDA**, listed and usable next to the add-on's own voices.
- **Voice packs**, imported from a zip or exported back to one, kept outside the add-on so they survive an update.
- **Online mode.** Add your own Gemini API key and the online voice speaks with it. No key is included and none is needed for the offline voices.

## The voice pages

Tools, AF TTS opens Download voices and Manage voices. Both have a search box and filters for engine, language and quality, a check list where Space ticks a voice and Select All ticks the list, a Listen button on every voice, and a details box with the voice's language, engine, licence, size and the publisher's own note. A voice is downloaded, heard and removed on its own.

## Engines and where each one comes from

| Engine | Languages | Source |
| --- | --- | --- |
| [Fasih](https://github.com/riadassoum/Fasih) and [RHVoice](https://github.com/RHVoice/RHVoice) | Arabic, English | [riadassoum/Fasih](https://github.com/riadassoum/Fasih), [RHVoice/RHVoice](https://github.com/RHVoice/RHVoice) |
| [Piper](https://github.com/rhasspy/piper) | Arabic, English | [rhasspy/piper](https://github.com/rhasspy/piper) |
| [Kokoro](https://github.com/hexgrad/kokoro) | English | [hexgrad/kokoro](https://github.com/hexgrad/kokoro) |
| [KittenTTS](https://github.com/KittenML/KittenTTS) | English | [KittenML/KittenTTS](https://github.com/KittenML/KittenTTS) |
| [Matcha-TTS](https://github.com/shivammehta25/Matcha-TTS) | English | [shivammehta25/Matcha-TTS](https://github.com/shivammehta25/Matcha-TTS) |
| [Supertonic](https://github.com/Supertone-Inc/supertonic) | Arabic, English | [Supertone-Inc/supertonic](https://github.com/Supertone-Inc/supertonic) |
| [PocketTTS](https://github.com/kyutai-labs/pocket-tts) | English | [kyutai-labs/pocket-tts](https://github.com/kyutai-labs/pocket-tts) |
| [Nabra](https://github.com/PlanetBlindTech) | Arabic | [PlanetBlindTech](https://github.com/PlanetBlindTech) |
| [TinyVoca](https://github.com/riadassoum/Fasih) | Arabic (with Egyptian, Levantine and Saudi dialect rules), English | the tiny-voca models, carried by [Fasih](https://github.com/riadassoum/Fasih) |
| [Phonon](https://github.com/OnjLouis/phononNVDA) | Arabic, English | [OnjLouis/phononNVDA](https://github.com/OnjLouis/phononNVDA), [Gradium's model](https://huggingface.co/gradium/phonon-40m-multilingual) |
| [Cadence Pulse](https://github.com/notex29/cadence-pulse-android-sdk) | Arabic, English | [notex29](https://github.com/notex29/cadence-pulse-android-sdk), used with attribution |
| [MMS](https://huggingface.co/facebook/mms-tts-ara) | Arabic | [facebook/mms-tts-ara](https://huggingface.co/facebook/mms-tts-ara), converted to ONNX by this project |
| [Gemini](https://ai.google.dev/gemini-api/docs/speech-generation) | Arabic, English | online, with your own API key |

The voices themselves are published by these projects. AF TTS does not bundle them: each voice is downloaded by you from its publisher, under that publisher's licence, and the licence is shown on the voice's own row.

## Code

- `addon/synthDrivers/aftts/` is the synthesizer: the voice catalogue, the download and storage of voices, the neural engines, the RHVoice and Fasih engine, the Arabic and English text front ends, the online voice, the settings window and the voice pages.
- `addon/globalPlugins/afttsPlugin.py` is the NVDA menu.
- `addon/locale/` holds the Arabic translation.
- `tools/` builds the translation catalogues and the samples.

## Building

The add-on is a plain NVDA add-on folder. To build the package, run `bash build.sh` in the project root; the result is `dist/AF TTS <version>.nvda-addon`. The samples that ship with it are made by `tools/make_pack_samples.py` from each publisher's own clip.

## Licences

The add-on is GPL-3.0. The components it carries keep their own licences, listed in `NOTICE.txt` inside the add-on: Fasih and its pronunciation stack (GPL-3.0, Riad Assoum), RHVoice (GPL-2.0), Barq and its dictionary (GPL-3.0, Planet BlindTech), Syntherceptor (GPL-2.0, James Teh), the sherpa-onnx runtime (Apache-2.0). The Meta MMS Arabic voice is CC BY-NC 4.0, is not part of the package, and is downloaded separately with its attribution and non-commercial restriction.

## Thank you

Thank you to every project and every person whose voices and code made this add-on possible:

- [**PlanetBlindTech**](https://github.com/PlanetBlindTech) for the [Barq](https://github.com/PlanetBlindTech/barq) Arabic diacritizer, for the Arabic voices they train, and for the Android edition of Fasih this work learns from.
- [**Riad Assoum**](https://github.com/riadassoum) for [Fasih](https://github.com/riadassoum/Fasih), its pronunciation stack and its Arabic voices.
- [**The RHVoice project**](https://github.com/RHVoice/RHVoice) and everyone who recorded for it, for the engine Fasih is built on.
- [**k2-fsa**](https://github.com/k2-fsa/sherpa-onnx) for sherpa-onnx and its voice releases, and [**Microsoft**](https://github.com/microsoft/onnxruntime) for ONNX Runtime.
- [**rhasspy and the Piper project**](https://huggingface.co/rhasspy/piper-voices) for the Piper voices and their recordings.
- [**hexgrad**](https://huggingface.co/hexgrad/Kokoro-82M) for Kokoro, [**KittenML**](https://github.com/KittenML/KittenTTS) for Kitten TTS, [**shivammehta25**](https://github.com/shivammehta25/Matcha-TTS) for Matcha TTS and [**coqui-ai**](https://github.com/coqui-ai/TTS) for Coqui TTS.
- [**Meta**](https://huggingface.co/facebook/mms-tts-ara) for the MMS Arabic voice, and [**kyutai**](https://github.com/kyutai-labs/pocket-tts) for PocketTTS.
- [**oddadmix**](https://huggingface.co/oddadmix/Nabra-82M-v0.1) for the Nabra voice and [**Supertone**](https://huggingface.co/Supertone/supertonic-3) for Supertonic.
- [**Muhammed Nazeem**](https://huggingface.co/MuhammedNazeem) for the tiny-voca models behind the TinyVoca engine.
- [**OnjLouis**](https://github.com/OnjLouis/phononNVDA) for the Phonon engine and its language packs, and [**Gradium**](https://huggingface.co/gradium/phonon-40m-multilingual) for the Phonon model and voices.
- [**Zakaria Belhadi (Notex29)**](https://github.com/notex29/cadence-pulse-android-sdk) for Cadence Pulse and its voices.
- [**James Teh**](https://github.com/jcsteh/syntherceptor) for Syntherceptor, which brings these voices to other programs.
- [**Google**](https://ai.google.dev/gemini-api/docs/speech-generation) for the Gemini speech service, which the online voice uses with your own key.
- [**NVDA**](https://github.com/nvaccess/nvda) for the screen reader this add-on lives in, and everyone who tests and reports, especially the screen reader users who made the details matter.

Nothing here would exist without them.
