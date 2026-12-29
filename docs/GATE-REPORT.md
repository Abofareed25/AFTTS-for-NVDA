# AF TTS 1.0 — the gate report

This is the pre-upload record. It is written to be read as it is: what was checked here, what has
never run anywhere, and the exact list of things the first Windows install will be the first to test.

## What was verified offline

Everything below was run in a Linux sandbox against the same code that is in the package.

- **The add-on's own test suite** (`test/run_tests.py`): the synth driver, the voice catalogue, the
  download and install paths, the registry, the samples, the text processing, the Arabic and English
  catalogues. Green.
- **Fasih's pronunciation stack**: the dictionary rules, the Arabic numbers/dates/currency reading
  ("25/7/2026" to "الخامس والعشرين من يوليو…", "1500$" to "ألف وخمسمئة دولار", "10:30" to "العاشرة
  والنصف"), the English front end ("$12.50" to "12 dollars and 50 cents", "Alt+F4" to "Alt F four"),
  and the connected-speech handling ("الرَّجُلُ" to "ٱلرَّجُل" at a phrase end).
- **The output stage**: a quiet tone comes out about twice as loud (6 dB of make-up gain), a
  full-scale tone is held at the ceiling instead of clipping, and the length is unchanged.
- **Voice packs**: the Fasih and RHVoice lists are parsed, the out-of-scope languages are dropped,
  a pack installs and removes through stand-ins, and the shipped snapshot fills the Download page
  with 63 pack rows and no network at all.
- **Samples**: all 170 rows carry a shipped sample, every one checked as real audio (over half a
  second, with signal). 131 were made at build time from each voice's own model; 39 are the
  publishers' own clips of that same voice; 10 TinyVoca and 2 Cadence Pulse voices were recorded
  here with the publisher's own model and front end because no clip of them was published.
  `samples/SOURCES.json` records where each came from, and no voice ever plays another voice's
  audio.
- **The MMS Arabic export**: converted from Meta's PyTorch checkpoint to ONNX, loaded through
  sherpa-onnx and made to speak (3.3 s of real audio).
- **The text and package checks**: every module compiles, pyflakes is clean apart from the `_` that
  NVDA injects, the package contains the trainer, both catalogues, the samples and the new Barq
  library, and the release script refuses to run with a missing asset.

### The three engines added at his request (TinyVoca, Phonon, Cadence Pulse)

Added after the first gate review, when he said no single version until everything is in it.

- **TinyVoca**: 47 rows (33 Arabic, 14 English) built from Fasih's own catalogue, its dialect word
  lists carried, and the models downloaded one at a time. Verified here: one model downloaded over
  its real address, its published SHA-256 accepted, the manifest written, the voice marked installed,
  and per-voice removal behaving as designed (the model stays while a sibling voice needs it).
- **Phonon**: 48 rows (6 Arabic, 42 English). Verified here: the publisher's lists read live, the
  runtime (134 MB) and the Arabic language pack (105 MB) downloaded over their real addresses, both
  checksums accepted, the files placed where the engine looks, 48 voice descriptions recorded, and
  the engine's own voice list then naming Ammar, Asma, Bilal, Suhaib and Tala as Arabic.
- **Cadence Pulse**: 6 rows (Tariq, Layla; Daniel, Claire and their earlier tunings). Verified here:
  the engine and its voice files downloaded from the author's repository at the pinned commit, every
  SHA-256 accepted, the licence file kept beside them, the manifest written.
- **The ONNX Runtime they need** is taken out of the sherpa-onnx wheel the add-on already carries,
  not downloaded and not licensed in a second time.
- The three engines' modules are Fasih's, carried unmodified; the four helpers they expect from
  Fasih's neural module are provided by `vendor/tinyvoca/neural.py`, so nothing was rewritten into a
  lookalike.

**The package as it stands**: 59.8 MB, 500 entries; the source archive beside it, 59.9 MB, no
token inside. The catalogue holds 170 voices, all reachable from the Download page, with no
duplicate keys and a licence on every row.

## What has never run anywhere

This is the list that matters. None of it has been executed on Windows or inside NVDA.

- **Installing the add-on and selecting AF TTS as a synthesizer.** The first install is the first test.
- **Every dialog, with NVDA speaking**: the voices window and its two pages, the Gemini page, the
  SAPI window, the check lists, the training window. Their layout, tab order and announcements.
- **Audio output**: whether speech actually comes out of the speakers, at the right rate and pitch,
  and whether the volume setting behaves.
- **The neural engine on Windows**: the sherpa-onnx runtime unpacking and loading, and a downloaded
  voice speaking.
- **RHVoice and Fasih loading**: `RHVoice.dll` loading in 64-bit NVDA, the bundled voices being
  listed, and a Fasih voice speaking. In 32-bit NVDA the native Barq and Rawi libraries cannot load
  and the built-in tashkeel rule is used instead.
- **Barq v2026.12.29 and Rawi** actually loading and diacritizing.
- **SAPI 5**: adding a voice to the Windows voice list, removing it, and speaking from another
  program through Syntherceptor.
- **Gemini**: a real request with a real key.
- **Downloading a voice from its publisher** through NVDA's own network stack, and importing a pack
  from a zip.
- **The training window**: fetching the embedded Python, running a training job, and importing the
  voice it produces.
- **Right-to-left layout in Arabic** on Windows.
- **The catalogue refresh** on a real network from inside NVDA.
- **TinyVoca, Phonon and Cadence Pulse speaking.** Their modules import here and their downloads
  work here, but each needs Windows, its own host program and its model at run time. The first sound
  on his machine is the first test. If one fails, the driver falls back to another voice of the same
  language rather than to silence.
- **The ONNX Runtime the three engines load**, taken from the sherpa wheel and handed to their host
  programs, has never been loaded on Windows.

## Requirement checklist

| # | Requirement | State |
| --- | --- | --- |
| 1 | One synthesizer, settings in his order | In |
| 2 | Mixing with installed synthesizers | In |
| 3 | Tools, AF TTS: voices, Gemini, SAPI | In |
| 4 | Download page: search, three filters, Listen, progress, cancel | In |
| 5 | Manage page: size, Listen, Remove, open folder | In |
| 6 | Arabic and English inside one sentence | In |
| 7 | Hebrew removed | In |
| 8 | Every engine inside the add-on | In: TinyVoca (with its dialect table), Phonon and Cadence Pulse added |
| 9 | No downloadable voice pre-installed | In |
| 10 | Auto-updating catalogues (sherpa, Fasih, RHVoice) | In |
| 11 | Installed synthesizers listed as available | In |
| 12 | Samples for every voice | 170 of 170. Each one verified: real audio, over half a second, in the voice's own language |
| 13 | Import, export, multi-select, batches | In |
| 14 | Voice training | In |
| 15 | SAPI 5 window | In |
| 16 | UI language and right-to-left | In |
| 17 | NVDA 2026+ | In (minimum 2026.1) |
| 18 | Accessibility audit | Written below; not run on Windows |
| 19 | Version, author, URL | In |
| 20 | Review, go-ahead, upload | Review done, upload waiting on his yes |

**Closed since the first review**: the dialect table came in with TinyVoca, as he asked. Its three
word lists (Egyptian, Levantine, Saudi) travel in the package and are read by TinyVoca's own text
front end, so its dialect voices read by their dialect's rules without a setting.

## Accessibility audit

Every window is a normal NVDA dialog built from NVDA's own GUI helpers, so NVDA's own focus and
announcement behaviour applies. Per window:

- **Voices window** (Download page): search field with its label, three dropdowns each with a
  visible label and an accessible name, a check list named "Voices you can download" where Space
  ticks a row, a read-only details box named "About this voice", and buttons: Listen, Download,
  Cancel download, Select All, Select none. The progress bar is named, and every state change is
  also spoken through NVDA's message channel, not only shown on screen.
- **Manage page**: view dropdown, search field, the check list, the details box, Listen, Remove,
  Open the voices folder, Select All, Select none, and the speaker spinner with its label, shown
  only for multi-speaker voices.
- **Gemini page**: key field (password style, named), Save key, Get a key, Test the voice.
- **SAPI window**: the voice check list, Add to SAPI 5, Remove from SAPI 5, Select All, Clear, and a
  read-only list of the SAPI 5 engines already installed.
- **Check list dialog** used by Import and Export: a named list, Select All, Clear, OK and Cancel.
- **Training window**: Fasih's trainer, which was built for NVDA and labels its own controls.

- **The three new engines' rows** go through the same check list and details box as every other
  voice: name, engine, language, size and the licence sentence are all in the read-only details box
  that NVDA reads, and the download progress and every failure are spoken, not only drawn. Nothing
  was added to the interface for them, so no new focus order is introduced.

Keyboard: every action is a button or a list, reachable by Tab; no action needs a mouse; nothing is
hidden behind a right-click. Every failure path speaks a message rather than only writing to the log.

Not verified: how NVDA actually announces these on Windows, and the tab order in practice.

## Known limits, stated plainly

- **en-pocket** has no shipped sample: PocketTTS will not speak without a reference recording, and
  the engine interface here has no way to pass one. Its Listen says to download it first.
- **MMS Arabic** is CC BY-NC 4.0: it is published as the `voices` release on the project's GitHub
  page and downloaded from there, with its notice inside the archive and its attribution on the row.
  Verified: the published file downloads back byte for byte and installs through the add-on's own
  path.
- **Phonon's voice list is a snapshot** taken on 29 December 2026 (48 Arabic and English voices).
  Fasih reads Gradium's list live each time; this add-on ships the snapshot, so a voice Gradium adds
  later appears after an update. TinyVoca's catalogue is Fasih's own snapshot for the same reason.
- **Every row now has a sample of that very voice**, and where the publisher published none it was
  recorded here with the publisher's own model and its own front end: 10 TinyVoca voices with the
  models' own ONNX files and code, and 2 Cadence Pulse tunings with the author's own Linux build of
  the same engine. PocketTTS speaks in a voice it is given, so the add-on now ships kyutai's Loona
  clip as that voice (CC BY 4.0, credited in NOTICE) and the row says so; without it the row could
  not speak at all, which was a real fault and is fixed.
- **The three new engines' models do not ship inside the package**: TinyVoca's are Apache-2.0,
  Phonon's CC BY-NC 4.0, Cadence Pulse's proprietary but free to use with attribution. Each is
  downloaded on request from its publisher's own address, with its licence on the voice row and in
  NOTICE.txt.
- **Fasih's trainer window** is Fasih's own dialog under our menu entry, not a rebuilt window.
- **32-bit NVDA**: the native Barq and Rawi libraries are 64-bit only; the built-in tashkeel rule is
  used instead.
