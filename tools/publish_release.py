#!/usr/bin/env python3
"""Publish AF TTS for NVDA to GitHub: the repository page, the release, and its assets.

Run only after the add-on has been approved for upload. It reads the temporary token from
.gh-release-token in the project root and never prints it.

    python3 tools/publish_release.py --check      # shows what it would do, changes nothing
    python3 tools/publish_release.py             # creates the repository, the release and the assets

Assets uploaded, each with its own notice beside it in the release description:
    dist/AF TTS <version>.nvda-addon   the add-on itself
    dist/aftts-source-<version>.zip    the source of that release
    /downloads/mms-ara-onnx.tar.bz2    Meta's MMS Arabic voice, CC BY-NC 4.0, converted by us
    /downloads/Linda-Premium-voice-pack.zip   the Linda premium voice pack
"""
import argparse
import json
import os
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(ROOT, ".gh-release-token")
OWNER = "Abofareed25"
REPO = "AFTTS-for-NVDA"
TAG = "v1.0"
VERSION = "1.0"
API = "https://api.github.com"

ADDON = os.path.join(ROOT, "dist", "AF TTS %s.nvda-addon" % VERSION)
SOURCE = os.path.join(ROOT, "dist", "aftts-source-%s.zip" % VERSION)
ASSETS = [
	ADDON,
	SOURCE,
]

RELEASE_BODY = """First release of AF TTS for NVDA.

**In this release**
- `AF TTS 1.0.nvda-addon`: the add-on itself, for NVDA 2026.1 and later. Install it with NVDA's Add-on Store, Install from file.
- `aftts-source-1.0.zip`: the complete source of this release.

**What it does**
One synthesizer for Arabic and English with the voices you choose, switching by itself inside the same sentence. Every engine lives inside the add-on: Fasih and RHVoice, Piper, Kokoro, Kitten, Matcha, Supertonic, PocketTTS, Nabra, TinyVoca with its Egyptian, Levantine and Saudi dialect rules, Phonon, Cadence Pulse and Meta's MMS Arabic, plus the Gemini online voice with your own key. Every synthesizer already installed in NVDA is listed beside them.

Voices are downloaded one at a time from their publishers, each with a sample you can hear before downloading it, and each is removed on its own. Nothing is bundled: the add-on fetches what you choose.

Meta's MMS Arabic voice is published separately in the voices release, because its licence keeps it out of the add-on package.

Requires NVDA 2026.1 or later. Windows 64-bit.
"""


def token():
	with open(TOKEN_FILE, "r", encoding="utf-8") as f:
		value = f.read().strip()
	if not value:
		raise SystemExit("no token in %s" % TOKEN_FILE)
	return value


def call(method, path, body=None, token_value=None, raw=None, content_type="application/json"):
	url = path if path.startswith("http") else API + path
	data = raw if raw is not None else (json.dumps(body).encode("utf-8") if body is not None else None)
	request = urllib.request.Request(url, data=data, method=method)
	request.add_header("Authorization", "Bearer %s" % token_value)
	request.add_header("Accept", "application/vnd.github+json")
	request.add_header("User-Agent", "AFTTS-release")
	if data is not None:
		request.add_header("Content-Type", content_type)
	try:
		with urllib.request.urlopen(request, timeout=120) as response:
			payload = response.read()
			return response.status, (json.loads(payload) if payload else {})
	except urllib.error.HTTPError as error:
		body_text = error.read().decode("utf-8", "replace")[:400]
		return error.code, {"error": body_text}


def ensure_repo(token_value):
	status, data = call("GET", "/repos/%s/%s" % (OWNER, REPO), token_value=token_value)
	if status == 200:
		print("repository exists:", data.get("html_url"))
		return data
	status, data = call(
		"POST",
		"/user/repos",
		{
			"name": REPO,
			"description": "The ultimate open source TTS for NVDA — every open source TTS in one place.",
			"homepage": "",
			"private": False,
			"has_issues": True,
			"has_wiki": False,
		},
		token_value=token_value,
	)
	if status not in (200, 201):
		raise SystemExit("could not create the repository: %s %s" % (status, data))
	print("repository created:", data.get("html_url"))
	return data


def put_file(token_value, path, content, message):
	import base64

	status, data = call("GET", "/repos/%s/%s/contents/%s" % (OWNER, REPO, path), token_value=token_value)
	sha = data.get("sha") if status == 200 else None
	body = {
		"message": message,
		"content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
	}
	if sha:
		body["sha"] = sha
	status, data = call("PUT", "/repos/%s/%s/contents/%s" % (OWNER, REPO, path), body, token_value=token_value)
	if status not in (200, 201):
		raise SystemExit("could not write %s: %s %s" % (path, status, data))
	print("wrote", path)


def ensure_release(token_value):
	status, data = call("GET", "/repos/%s/%s/releases/tags/%s" % (OWNER, REPO, TAG), token_value=token_value)
	if status == 200:
		print("release exists:", data.get("html_url"))
		return data
	status, data = call(
		"POST",
		"/repos/%s/%s/releases" % (OWNER, REPO),
		{
			"tag_name": TAG,
			"name": "AF TTS %s for NVDA" % VERSION,
			"body": RELEASE_BODY,
			"draft": False,
			"prerelease": False,
		},
		token_value=token_value,
	)
	if status not in (200, 201):
		raise SystemExit("could not create the release: %s %s" % (status, data))
	print("release created:", data.get("html_url"))
	return data


def existing_assets(release):
	status, data = call("GET", release["assets_url"], token_value=token())
	if status != 200:
		return {}
	return {asset["name"]: asset["browser_download_url"] for asset in data}


def upload_asset(token_value, release, path):
	name = os.path.basename(path)
	if not os.path.isfile(path):
		raise SystemExit("missing asset: %s" % path)
	size = os.path.getsize(path)
	print("uploading %s (%.1f MB)" % (name, size / 1000000.0))
	url = "https://uploads.github.com/repos/%s/%s/releases/%d/assets?name=%s" % (
		OWNER,
		REPO,
		release["id"],
		urllib.request.quote(name),
	)
	with open(path, "rb") as handle:
		raw = handle.read()
	status, data = call("POST", url, token_value=token_value, raw=raw, content_type="application/octet-stream")
	if status not in (200, 201):
		raise SystemExit("upload failed for %s: %s %s" % (name, status, data))
	print("uploaded", data.get("browser_download_url"))
	return data.get("browser_download_url")


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument("--check", action="store_true", help="show what would happen, change nothing")
	args = parser.parse_args()

	missing = [path for path in ASSETS if not os.path.isfile(path)]
	if missing:
		raise SystemExit("missing before publishing:\n  " + "\n  ".join(missing))

	if args.check:
		print("would publish to https://github.com/%s/%s" % (OWNER, REPO))
		print("release:", TAG, "AF TTS %s for NVDA" % VERSION)
		for path in ASSETS:
			print("  asset: %s (%.1f MB)" % (os.path.basename(path), os.path.getsize(path) / 1000000.0))
		print("page: docs/repo/README.md and docs/repo/README.ar.md")
		return

	value = token()
	status, me = call("GET", "/user", token_value=value)
	if status != 200 or me.get("login") != OWNER:
		raise SystemExit("the token does not belong to %s" % OWNER)
	print("signed in as", me.get("login"))

	ensure_repo(value)
	with open(os.path.join(ROOT, "docs", "repo", "README.md"), encoding="utf-8") as handle:
		put_file(value, "README.md", handle.read(), "AF TTS for NVDA: the page")
	with open(os.path.join(ROOT, "docs", "repo", "README.ar.md"), encoding="utf-8") as handle:
		put_file(value, "README.ar.md", handle.read(), "AF TTS for NVDA: الصفحة العربية")
	release = ensure_release(value)
	done = existing_assets(release)
	for path in ASSETS:
		name = os.path.basename(path)
		if name in done:
			print("already there:", done[name])
			continue
		upload_asset(value, release, path)
	print("done:", release.get("html_url"))


if __name__ == "__main__":
	main()
