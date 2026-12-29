# -*- coding: utf-8 -*-
"""Make the Listen sample for every voice pack that ships in the catalogue.

The publishers publish one short clip per voice (Ogg or MP3, which NVDA cannot play). This turns each
into a 16 kHz mono WAV kept in synthDrivers/aftts/samples/<key>.wav, so Listen works on a row before
the voice is downloaded. Run from the project root: python3 tools/make_pack_samples.py
"""
import json
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "src", "addon", "synthDrivers", "aftts", "data", "packs.json")
OUT = os.path.join(ROOT, "src", "addon", "synthDrivers", "aftts", "samples")
TMP = "/tmp/pack-samples"
SECONDS = 8
UA = {"User-Agent": "AFTTS-NVDA/1.0 (+https://github.com/Abofareed25)"}


def main():
	os.makedirs(OUT, exist_ok=True)
	os.makedirs(TMP, exist_ok=True)
	with open(DATA, encoding="utf-8") as f:
		sources = json.load(f)["sources"]
	made = skipped = failed = 0
	for _name, source in sources.items():
		for entry in source.get("entries") or []:
			key = entry["key"]
			target = os.path.join(OUT, key + ".wav")
			if os.path.isfile(target) and os.path.getsize(target) > 4096:
				skipped += 1
				continue
			url = entry.get("sample")
			if not url:
				continue
			raw = os.path.join(TMP, key + os.path.splitext(url)[1])
			try:
				request = urllib.request.Request(url, headers=UA)
				with urllib.request.urlopen(request, timeout=30) as response, open(raw, "wb") as out:
					out.write(response.read())
				subprocess.run(
					["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-t", str(SECONDS),
					 "-ac", "1", "-ar", "16000", "-acodec", "pcm_s16le", target],
					check=True,
				)
				os.remove(raw)
				made += 1
			except Exception as error:
				failed += 1
				print("failed %s: %s" % (key, error))
	print("made %d, kept %d, failed %d" % (made, skipped, failed))


if __name__ == "__main__":
	main()
