# -*- coding: utf-8 -*-
"""Write the Arabic and English gettext catalogues for the add-on."""
import io, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ar import AR

ROOT = os.path.dirname(HERE)
ADDON = os.path.join(ROOT, "src", "addon")
HEADER = (
	"Project-Id-Version: AF TTS\n"
	"Report-Msgid-Bugs-To: \n"
	"PO-Revision-Date: 2026-12-29 00:00+0200\n"
	"Last-Translator: Abu Fareed\n"
	"Language-Team: %s\n"
	"Language: %s\n"
	"MIME-Version: 1.0\n"
	"Content-Type: text/plain; charset=UTF-8\n"
	"Content-Transfer-Encoding: 8bit\n"
	"Plural-Forms: nplurals=6; plural=(n==0 ? 0 : n==1 ? 1 : n==2 ? 2 : n%%100>=3 && n%%100<=10 ? 3 : n%%100>=11 ? 4 : 5);\n"
)


def po_escape(text):
	return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")


def write_po(path, catalog, language):
	lines = ['msgid ""', 'msgstr ""']
	for line in (HEADER % (language, language)).split("\n"):
		if line:
			lines.append('"%s"' % po_escape(line))
	lines.append("")
	for msgid in sorted(catalog):
		lines.append('msgid "%s"' % po_escape(msgid))
		lines.append('msgstr "%s"' % po_escape(catalog[msgid]))
		lines.append("")
	io.open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines))


def write_mo(path, catalog, language):
	catalog = dict(catalog)
	catalog[""] = HEADER % (language, language)
	items = sorted(catalog.items())
	msgids = b""
	msgstrs = b""
	orig_table = []
	trans_table = []
	offset = 0
	for msgid, msgstr in items:
		raw_id = msgid.encode("utf-8")
		orig_table.append((len(raw_id), offset))
		msgids += raw_id + b"\x00"
		offset += len(raw_id) + 1
	offset = 0
	for msgid, msgstr in items:
		raw_str = msgstr.encode("utf-8")
		trans_table.append((len(raw_str), offset))
		msgstrs += raw_str + b"\x00"
		offset += len(raw_str) + 1
	count = len(items)
	header_size = 7 * 4
	orig_start = header_size
	trans_start = orig_start + count * 8
	data_start = trans_start + count * 8
	out = struct.pack("<7I", 0x950412DE, 0, count, orig_start, trans_start, 0, 0)
	for length, off in orig_table:
		out += struct.pack("<2I", length, data_start + off)
	for length, off in trans_table:
		out += struct.pack("<2I", length, data_start + len(msgids) + off)
	out += msgids + msgstrs
	io.open(path, "wb").write(out)


def main():
	msgids = set(json.load(io.open(os.path.join("/tmp", "strings.json"), encoding="utf-8"))) | set(AR)
	ar = {}
	en = {}
	for msgid in msgids:
		ar[msgid] = AR.get(msgid, "")
		en[msgid] = msgid
	for language, catalog in (("ar", ar), ("en", en)):
		folder = os.path.join(ADDON, "locale", language, "LC_MESSAGES")
		os.makedirs(folder, exist_ok=True)
		write_po(os.path.join(folder, "nvda.po"), catalog, language)
		write_mo(os.path.join(folder, "nvda.mo"), catalog, language)
		print(language, len(catalog), "strings ->", folder)


if __name__ == "__main__":
	main()
