# AF TTS for NVDA - preparing text before it reaches a voice.
# Copyright (C) 2026 Abu Fareed. GPL-3.0.
#
# The same work the Android app does before speaking: split the text by
# language, read Arabic vowel marks, and say numbers, emoji and punctuation
# when the user asks for them.

import re

ARABIC = re.compile("[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
LATIN = re.compile("[A-Za-z\u00C0-\u024F]")
HEBREW = re.compile("[\u0590-\u05FF\uFB1D-\uFB4F]")
MARKS = "\u064B-\u0652\u0653-\u0655\u0670"
MARKS_RE = re.compile("[" + MARKS + "]")
DIGITS_RE = re.compile(r"\d[\d.,\u0660-\u0669]*")
NUMBER_RE = re.compile(r"[0-9\u0660-\u0669]+(?:[.,][0-9\u0660-\u0669]+)?")


def hasArabic(text):
	return bool(ARABIC.search(text))


def _classOf(ch):
	if ARABIC.match(ch):
		return "ar"
	if HEBREW.match(ch):
		return "he"
	if LATIN.match(ch):
		return "en"
	return None


def splitByScript(text, baseLang=None):
	"""Split text into runs of Arabic, Latin, or another language, keeping the order."""
	if not text:
		return []
	root = (baseLang or "").split("_")[0].lower()
	if root and root not in ("ar", "en", "he"):
		return [(baseLang, text)]
	runs = []
	pending = []
	for ch in text:
		kind = _classOf(ch)
		if kind is None:
			if runs:
				runs[-1][1].append(ch)
			else:
				pending.append(ch)
			continue
		if runs and runs[-1][0] == kind:
			runs[-1][1].append(ch)
		else:
			runs.append([kind, pending + [ch]])
			pending = []
	if pending:
		if runs:
			runs[-1][1].extend(pending)
		else:
			runs.append([baseLang or "en", pending])
	return [(kind, "".join(chars)) for kind, chars in runs if "".join(chars).strip()]


def stripTashkeel(text):
	return MARKS_RE.sub("", text)


def normalizeArabicPunctuation(text):
	return (
		text.replace("\u060C", ",")
		.replace("\u061B", ";")
		.replace("\u061F", "?")
		.replace("\u2026", "...")
	)


# ---------------------------------------------------------------- numbers

_EN_ONES = [
	"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
	"ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
	"seventeen", "eighteen", "nineteen",
]
_EN_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]

_AR_ONES = [
	"صفر", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة",
	"عشرة", "أحد عشر", "اثنا عشر", "ثلاثة عشر", "أربعة عشر", "خمسة عشر", "ستة عشر",
	"سبعة عشر", "ثمانية عشر", "تسعة عشر",
]
_AR_TENS = ["", "", "عشرون", "ثلاثون", "أربعون", "خمسون", "ستون", "سبعون", "ثمانون", "تسعون"]
_AR_HUNDREDS = [
	"", "مئة", "مئتان", "ثلاثمئة", "أربعمئة", "خمسمئة", "ستمئة", "سبعمئة", "ثمانمئة", "تسعمئة",
]


def _englishBelow1000(n):
	parts = []
	if n >= 100:
		parts.append(_EN_ONES[n // 100] + " hundred")
		n %= 100
	if n:
		if parts:
			parts.append("and")
		if n < 20:
			parts.append(_EN_ONES[n])
		else:
			tens, ones = divmod(n, 10)
			word = _EN_TENS[tens]
			if ones:
				word += "-" + _EN_ONES[ones]
			parts.append(word)
	return " ".join(parts)


def englishNumber(n):
	if n == 0:
		return "zero"
	parts = []
	for value, name in (
		(1000000000, "billion"),
		(1000000, "million"),
		(1000, "thousand"),
	):
		if n >= value:
			count, n = divmod(n, value)
			parts.append(_englishBelow1000(count) + " " + name)
	if n:
		parts.append(_englishBelow1000(n))
	return " ".join(p for p in parts if p)


def _arabicBelow1000(n):
	parts = []
	if n >= 100:
		parts.append(_AR_HUNDREDS[n // 100])
		n %= 100
	if n:
		if n < 20:
			parts.append(_AR_ONES[n])
		else:
			tens, ones = divmod(n, 10)
			if ones:
				parts.append(_AR_ONES[ones] + " و" + _AR_TENS[tens])
			else:
				parts.append(_AR_TENS[tens])
	return " و".join(p for p in parts if p)


def arabicNumber(n):
	if n == 0:
		return "صفر"
	parts = []
	for value, singular, dual, plural in (
		(1000000000, "مليار", "ملياران", "مليارات"),
		(1000000, "مليون", "مليونان", "ملايين"),
		(1000, "ألف", "ألفان", "آلاف"),
	):
		if n >= value:
			count, n = divmod(n, value)
			if count == 1:
				parts.append(singular)
			elif count == 2:
				parts.append(dual)
			elif count <= 10:
				parts.append(_arabicBelow1000(count) + " " + plural)
			else:
				parts.append(_arabicBelow1000(count) + " " + singular)
	if n:
		parts.append(_arabicBelow1000(n))
	return " و".join(parts)


def numberToWords(text, lang):
	"""Say the numbers in a text as words."""

	def replace(match):
		raw = match.group(0).replace("\u0660", "0").replace("\u0661", "1").replace("\u0662", "2")
		raw = raw.replace("\u0663", "3").replace("\u0664", "4").replace("\u0665", "5")
		raw = raw.replace("\u0666", "6").replace("\u0667", "7").replace("\u0668", "8").replace("\u0669", "9")
		raw = raw.replace(",", "")
		try:
			if "." in raw:
				whole, frac = raw.split(".", 1)
				wholeWord = arabicNumber(int(whole)) if lang == "ar" else englishNumber(int(whole))
				fracWord = " ".join(
					arabicNumber(int(d)) if lang == "ar" else englishNumber(int(d)) for d in frac
				)
				separator = " فاصلة " if lang == "ar" else " point "
				return wholeWord + separator + fracWord
			return arabicNumber(int(raw)) if lang == "ar" else englishNumber(int(raw))
		except (ValueError, TypeError):
			return match.group(0)

	return NUMBER_RE.sub(replace, text)


def digitsApart(text, lang):
	"""Read a number digit by digit, the way codes and phone numbers are read."""

	def replace(match):
		words = []
		for ch in match.group(0):
			if ch.isdigit():
				value = int(ch)
				words.append(arabicNumber(value) if lang == "ar" else englishNumber(value))
		return " ".join(words) if words else match.group(0)

	return NUMBER_RE.sub(replace, text)


# ---------------------------------------------------------------- emoji

EMOJI = {
	"\U0001F600": ("وجه مبتسم", "grinning face"),
	"\U0001F603": ("وجه مبتسم بعينين كبيرتين", "smiling face with big eyes"),
	"\U0001F604": ("وجه مبتسم بعينين ضاحكتين", "grinning face with smiling eyes"),
	"\U0001F601": ("وجه مبتسم بأسنان", "beaming face"),
	"\U0001F606": ("وجه يضحك بشدة", "laughing face"),
	"\U0001F605": ("وجه يضحك وعرق بارد", "sweat smiling face"),
	"\U0001F602": ("وجه يبكي من الضحك", "face with tears of joy"),
	"\U0001F923": ("وجه يتدحرج من الضحك", "rolling on the floor laughing"),
	"\U0001F642": ("وجه مبتسم قليلًا", "slightly smiling face"),
	"\U0001F643": ("وجه مقلوب", "upside down face"),
	"\U0001F609": ("وجه يغمز", "winking face"),
	"\U0001F60A": ("وجه مبتسم بعينين مبتسمتين", "smiling face with smiling eyes"),
	"\U0001F970": ("وجه بعيون قلوب", "smiling face with hearts"),
	"\U0001F60D": ("وجه بعيون قلب", "heart eyes"),
	"\U0001F618": ("وجه يقبل", "face blowing a kiss"),
	"\U0001F914": ("وجه يفكر", "thinking face"),
	"\U0001F610": ("وجه محايد", "neutral face"),
	"\U0001F611": ("وجه بلا تعبير", "expressionless face"),
	"\U0001F644": ("وجه يدير عينيه", "face with rolling eyes"),
	"\U0001F62E": ("وجه فاتح فمه", "face with open mouth"),
	"\U0001F62F": ("وجه صامت", "hushed face"),
	"\U0001F632": ("وجه مندهش", "astonished face"),
	"\U0001F622": ("وجه يبكي", "crying face"),
	"\U0001F62D": ("وجه يبكي بصوت", "loudly crying face"),
	"\U0001F621": ("وجه غاضب", "pouting face"),
	"\U0001F620": ("وجه عابس", "angry face"),
	"\U0001F92C": ("وجه بألفاظ نابية", "face with symbols on mouth"),
	"\U0001F634": ("وجه نائم", "sleeping face"),
	"\U0001F971": ("وجه يتثاءب", "yawning face"),
	"\U0001F92F": ("رأس ينفجر", "exploding head"),
	"\U0001F631": ("وجه يصرخ من الخوف", "face screaming in fear"),
	"\U0001F973": ("وجه محتفل", "partying face"),
	"\U0001F60E": ("وجه بنظارة شمسية", "smiling face with sunglasses"),
	"\U0001F913": ("وجه بعوينات", "nerd face"),
	"\U0001F44D": ("إبهام لأعلى", "thumbs up"),
	"\U0001F44E": ("إبهام لأسفل", "thumbs down"),
	"\U0001F44C": ("إشارة حسنا", "ok hand"),
	"\U0001F44F": ("تصفيق", "clapping hands"),
	"\U0001F64C": ("يدان مرفوعتان", "raising hands"),
	"\U0001F64F": ("يدان متضرعتان", "folded hands"),
	"\U0001F4AA": ("عضلة", "flexed biceps"),
	"\U0001F440": ("عينان", "eyes"),
	"\u2764": ("قلب أحمر", "red heart"),
	"\U0001F494": ("قلب مكسور", "broken heart"),
	"\U0001F525": ("نار", "fire"),
	"\u2B50": ("نجمة", "star"),
	"\U0001F389": ("احتفال", "party popper"),
	"\U0001F38A": ("مفرقعات", "confetti ball"),
	"\U0001F680": ("صاروخ", "rocket"),
	"\U0001F4DE": ("هاتف", "telephone"),
	"\U0001F4E7": ("بريد إلكتروني", "e-mail"),
	"\U0001F514": ("جرس", "bell"),
	"\U0001F512": ("قفل", "lock"),
	"\U0001F511": ("مفتاح", "key"),
	"\U0001F4A1": ("مصباح فكرة", "light bulb"),
	"\u23F0": ("منبه", "alarm clock"),
	"\U0001F4C5": ("تقويم", "calendar"),
	"\u2705": ("علامة صح", "check mark"),
	"\u274C": ("علامة خطأ", "cross mark"),
	"\u26A0": ("تحذير", "warning"),
	"\U0001F4CD": ("موقع", "round pushpin"),
	"\U0001F4F7": ("كاميرا", "camera"),
	"\U0001F3B5": ("نوتة موسيقية", "musical note"),
	"\U0001F4DA": ("كتب", "books"),
	"\U0001F4BB": ("حاسوب محمول", "laptop"),
	"\U0001F4F1": ("هاتف محمول", "mobile phone"),
}


def emojiToWords(text, lang):
	out = []
	for ch in text:
		if ch in EMOJI:
			out.append(" " + EMOJI[ch][0 if lang == "ar" else 1] + " ")
		elif "\U0001F000" <= ch <= "\U0001FAFF" or "\u2600" <= ch <= "\u27BF":
			out.append(" " + ("إيموجي" if lang == "ar" else "emoji") + " ")
		else:
			out.append(ch)
	return "".join(out)


# ---------------------------------------------------------------- punctuation

PUNCTUATION = {
	".": ("نقطة", "period"),
	",": ("فاصلة", "comma"),
	"?": ("علامة استفهام", "question mark"),
	"!": ("علامة تعجب", "exclamation mark"),
	";": ("فاصلة منقوطة", "semicolon"),
	":": ("نقطتان", "colon"),
	"-": ("شرطة", "dash"),
	"_": ("شرطة سفلية", "underscore"),
	"(": ("قوس فتح", "open parenthesis"),
	")": ("قوس إغلاق", "close parenthesis"),
	"[": ("قوس مربع فتح", "open bracket"),
	"]": ("قوس مربع إغلاق", "close bracket"),
	"{": ("قوس معقوف فتح", "open brace"),
	"}": ("قوس معقوف إغلاق", "close brace"),
	'"': ("علامة تنصيص", "quotation mark"),
	"'": ("علامة اقتباس", "apostrophe"),
	"/": ("شرطة مائلة", "slash"),
	"\\": ("شرطة مائلة عكسية", "backslash"),
	"%": ("بالمئة", "percent"),
	"@": ("آت", "at sign"),
	"#": ("مربع", "hash"),
	"&": ("و", "ampersand"),
	"*": ("نجمة", "asterisk"),
	"+": ("زائد", "plus"),
	"=": ("يساوي", "equals"),
	"<": ("أصغر من", "less than"),
	">": ("أكبر من", "greater than"),
	"|": ("خط عمودي", "vertical bar"),
	"~": ("تيلدا", "tilde"),
	"^": ("علامة إقحام", "caret"),
}

_SPEAK_SENTENCE_END_RE = re.compile(r"(\.{3}|[.?!])")
_SPEAK_PUNCT_RE = re.compile(r"(\.{3}|[.,?!;:\-_()\[\]{}\"'/\\%@#&*+=<>|~^])")


def punctuationToWords(text, lang, sentenceEndsOnly=False):
	def replace(match):
		token = match.group(0)
		if token == "...":
			return " " + ("نقطتان أفقيتان" if lang == "ar" else "ellipsis") + " "
		names = PUNCTUATION.get(token)
		if not names:
			return token
		return " " + names[0 if lang == "ar" else 1] + " "

	if sentenceEndsOnly:
		return _SPEAK_SENTENCE_END_RE.sub(replace, text)
	return _SPEAK_PUNCT_RE.sub(replace, text)


def stripPunctuation(text):
	return _SPEAK_PUNCT_RE.sub(" ", text)


# ---------------------------------------------------------------- vowel marks

_AR_LETTER_RE = re.compile("[\u0621-\u063A\u0641-\u064A\u0671\u067E\u0686\u06A4\u06AF]")


def _isArabicLetter(ch):
	return bool(_AR_LETTER_RE.match(ch))


def _vowelWord(word):
	word = word.replace("\u0640", "")
	n = len(word)
	if n == 1:
		return word
	out = []
	start = 0
	if n >= 4 and word[0] == "\u0627" and word[1] == "\u0644":
		out.append("\u0627\u0644\u0652")
		start = 2
	prevCons = False
	for k in range(start, n):
		ch = word[k]
		last = k == n - 1
		nxt = "" if last else word[k + 1]
		if ch in ("\u0627", "\u0649", "\u0671"):
			out.append(ch)
			prevCons = False
			continue
		if ch in ("\u0648", "\u064A") and prevCons and k > start:
			out.append(ch)
			prevCons = False
			continue
		out.append(ch)
		if ch == "\u0629":
			prevCons = False
			continue
		if last:
			out.append("\u0652")
			prevCons = False
			continue
		if nxt == "\u0627":
			vowel = "\u064E"
		elif nxt == "\u0648":
			vowel = "\u064F"
		elif nxt == "\u064A":
			vowel = "\u0650"
		elif ch == "\u0625":
			vowel = "\u0650"
		else:
			vowel = "\u064E"
		out.append(vowel)
		prevCons = True
	return "".join(out)


def basicTashkeel(text):
	"""A rule of thumb for vowel marks, used when no diacritizer is chosen."""
	out = []
	i = 0
	n = len(text)
	while i < n:
		ch = text[i]
		if not _isArabicLetter(ch):
			out.append(ch)
			i += 1
			continue
		j = i
		marked = False
		while j < n and (_isArabicLetter(text[j]) or MARKS_RE.match(text[j])):
			if MARKS_RE.match(text[j]):
				marked = True
			j += 1
		word = text[i:j]
		out.append(word if marked else _vowelWord(word))
		i = j
	return "".join(out)


# ---------------------------------------------------------------- entry point

def prepare(text, lang, settings):
	"""Prepare one run of text for a voice, following the user's reading options."""
	if not text:
		return text
	root = (lang or "").split("_")[0].lower()
	if root == "ar":
		text = normalizeArabicPunctuation(text)
		tashkeel = getattr(settings, "tashkeel", "off")
		if tashkeel and tashkeel != "off":
			from . import barq

			text = barq.diacritize(text, tashkeel)
		numbers = getattr(settings, "numbers", "auto")
		if numbers == "words":
			text = numberToWords(text, "ar")
		elif numbers == "digits":
			text = digitsApart(text, "ar")
	elif root == "en":
		numbers = getattr(settings, "numbers", "auto")
		if numbers == "words":
			text = numberToWords(text, "en")
		elif numbers == "digits":
			text = digitsApart(text, "en")
	emoji = getattr(settings, "emoji", "auto")
	if emoji == "names":
		text = emojiToWords(text, root if root in ("ar", "en") else "en")
	punctuation = getattr(settings, "punctuation", "auto")
	level = getattr(settings, "punctLevel", "all")
	if punctuation == "none" or level == "none":
		text = stripPunctuation(text)
	elif punctuation == "names":
		text = punctuationToWords(
			text,
			root if root in ("ar", "en") else "en",
			sentenceEndsOnly=(level == "some"),
		)
	return text
