#!/usr/bin/env python3
"""Publish the voice assets that live outside the add-on package, and nothing else.

Right now that is one file: the Meta MMS Arabic voice, converted to ONNX by this project.
It cannot go inside the GPL-3.0 add-on because its licence is CC BY-NC 4.0, so the add-on
downloads it from here, on the user's request, with attribution and the licence beside it.

    python3 tools/publish_voices.py --check    # what it would do, changes nothing
    python3 tools/publish_voices.py            # repository, README, release, assets

It reads the token from .gh-release-token and never prints it. Safe to run again: an existing
repository, release or asset is reused instead of being created twice.
"""
import argparse
import json
import os
import subprocess
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(ROOT, ".gh-release-token")
OWNER = "Abofareed25"
REPO = "AFTTS-for-NVDA"
TAG = "voices"
API = "https://api.github.com"

MMS = "/downloads/mms-ara-onnx.tar.bz2"
NOTICE_NAME = "mms-ara-NOTICE.txt"

README = """# AF TTS for NVDA: voice assets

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
"""

RELEASE_BODY = """Voice files that AF TTS for NVDA downloads on request.

**Meta MMS Arabic voice**, `mms-ara-onnx.tar.bz2`
- Source model: https://huggingface.co/facebook/mms-tts-ara
- Author: Meta AI (Fundamental AI Research), the MMS project
- Licence: CC BY-NC 4.0, https://creativecommons.org/licenses/by-nc/4.0/
- Converted to ONNX by AF TTS: the checkpoint was exported with an interface the add-on can run
  and the token table was written from the model's own vocabulary. No training, weights unchanged.
- Non-commercial use only. Not part of the GPL-3.0 add-on package; the add-on downloads it
  separately, on request, and shows this attribution with the voice.
- The same notice is inside the archive as `mms-ara/NOTICE.txt` and beside it as
  `mms-ara-NOTICE.txt`.
"""


def token():
	with open(TOKEN_FILE, "r", encoding="utf-8") as handle:
		value = handle.read().strip()
	if not value:
		raise SystemExit("no token in %s" % TOKEN_FILE)
	return value


def call(method, path, body=None, token_value=None, raw=None, content_type="application/json"):
	url = path if path.startswith("http") else API + path
	data = raw if raw is not None else (json.dumps(body).encode("utf-8") if body is not None else None)
	request = urllib.request.Request(url, data=data, method=method)
	request.add_header("Authorization", "Bearer %s" % token_value)
	request.add_header("Accept", "application/vnd.github+json")
	request.add_header("User-Agent", "AFTTS-voices")
	if data is not None:
		request.add_header("Content-Type", content_type)
	try:
		with urllib.request.urlopen(request, timeout=300) as response:
			payload = response.read()
			return response.status, (json.loads(payload) if payload else {})
	except urllib.error.HTTPError as error:
		return error.code, {"error": error.read().decode("utf-8", "replace")[:400]}


def ensure_repo(value):
	status, data = call("GET", "/repos/%s/%s" % (OWNER, REPO), token_value=value)
	if status == 200:
		print("repository exists:", data.get("html_url"))
		return data
	status, data = call(
		"POST",
		"/user/repos",
		{
			"name": REPO,
			"description": "AF TTS for NVDA: the voice files the add-on downloads on request.",
			"private": False,
			"has_issues": True,
			"has_wiki": False,
		},
		token_value=value,
	)
	if status not in (200, 201):
		raise SystemExit("could not create the repository: %s %s" % (status, data))
	print("repository created:", data.get("html_url"))
	return data


def put_readme(value):
	import base64

	path = "README.md"
	status, data = call("GET", "/repos/%s/%s/contents/%s" % (OWNER, REPO, path), token_value=value)
	sha = data.get("sha") if status == 200 else None
	body = {"message": "AF TTS: voice assets and their licences", "content": base64.b64encode(README.encode("utf-8")).decode("ascii")}
	if sha:
		body["sha"] = sha
	status, data = call("PUT", "/repos/%s/%s/contents/%s" % (OWNER, REPO, path), body, token_value=value)
	if status not in (200, 201):
		raise SystemExit("could not write the README: %s %s" % (status, data))
	print("wrote README.md")


def ensure_release(value):
	status, data = call("GET", "/repos/%s/%s/releases/tags/%s" % (OWNER, REPO, TAG), token_value=value)
	if status == 200:
		print("release exists:", data.get("html_url"))
		return data
	status, data = call(
		"POST",
		"/repos/%s/%s/releases" % (OWNER, REPO),
		{"tag_name": TAG, "name": "Voice files", "body": RELEASE_BODY, "draft": False, "prerelease": False},
		token_value=value,
	)
	if status not in (200, 201):
		raise SystemExit("could not create the release: %s %s" % (status, data))
	print("release created:", data.get("html_url"))
	return data


def existing(release, value):
	status, data = call("GET", release["assets_url"], token_value=value)
	if status != 200:
		return {}
	return {asset["name"]: asset["browser_download_url"] for asset in data}


def upload(value, release, path, name=None):
	name = name or os.path.basename(path)
	size = os.path.getsize(path)
	print("uploading %s (%.1f MB)" % (name, size / 1000000.0))
	url = "https://uploads.github.com/repos/%s/%s/releases/%d/assets?name=%s" % (
		OWNER,
		REPO,
		release["id"],
		urllib.parse.quote(name),
	)
	with open(path, "rb") as handle:
		raw = handle.read()
	status, data = call("POST", url, token_value=value, raw=raw, content_type="application/octet-stream")
	if status not in (200, 201):
		raise SystemExit("upload failed for %s: %s %s" % (name, status, data))
	print("uploaded", data.get("browser_download_url"))
	return data.get("browser_download_url")


def notice_path():
	out = os.path.join("/tmp", NOTICE_NAME)
	with open(out, "wb") as handle:
		subprocess.run(["tar", "xjf", MMS, "-O", "mms-ara/NOTICE.txt"], stdout=handle, check=True)
	return out


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument("--check", action="store_true")
	args = parser.parse_args()

	if not os.path.isfile(MMS):
		raise SystemExit("missing asset: %s" % MMS)
	notice = notice_path()

	if args.check:
		print("would publish to https://github.com/%s/%s" % (OWNER, REPO))
		print("release:", TAG, "- Voice files")
		print("  asset: %s (%.1f MB)" % (os.path.basename(MMS), os.path.getsize(MMS) / 1000000.0))
		print("  asset: %s (%d bytes)" % (NOTICE_NAME, os.path.getsize(notice)))
		return

	value = token()
	status, me = call("GET", "/user", token_value=value)
	if status != 200 or me.get("login") != OWNER:
		raise SystemExit("the token does not belong to %s" % OWNER)
	print("signed in as", me.get("login"))

	ensure_repo(value)
	put_readme(value)
	release = ensure_release(value)
	have = existing(release, value)
	if os.path.basename(MMS) in have:
		print("already uploaded:", have[os.path.basename(MMS)])
	else:
		print("url:", upload(value, release, MMS))
	if NOTICE_NAME in have:
		print("already uploaded:", have[NOTICE_NAME])
	else:
		upload(value, release, notice, NOTICE_NAME)


if __name__ == "__main__":
	main()
