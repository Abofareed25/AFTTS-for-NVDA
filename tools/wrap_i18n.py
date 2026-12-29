"""Wrap user-visible string literals in _() so NVDA's gettext can translate them."""
import ast, io, re, sys

DISPLAY_FUNCS = {
	"messageBox", "StaticText", "Button", "CheckBox", "RadioButton", "RadioBox",
	"Choice", "ListBox", "CheckListBox", "TextCtrl", "ComboBox", "message",
	"SetLabel", "SetName", "SetToolTip", "SetHelpText", "AddPage", "AppendSubMenu",
	"SapiError", "DownloadError", "Cancelled", "ValueError", "RuntimeError", "Error",
	"_add", "_error", "warn",
}
DISPLAY_ATTRS = {"message", "SetLabel", "SetName", "SetToolTip", "SetHelpText", "AddPage", "AppendSubMenu"}
SKIP_KWARGS = {"style", "size", "pos", "id", "name", "value", "wildcard", "message"}
NAME_HINTS = re.compile(r"(?i)(label|title|prompt|choices|pairs|names|filters|qualities|languages|engines|note|description|message)")
TECH = re.compile(r"^[A-Za-z0-9_\-\.:/\\%{}()<>|]+$")
ALLOW_SHORT = {
	"Arabic", "English", "Hebrew", "Low", "Medium", "High", "downloaded",
	"already available", "Listen", "Remove", "Download", "Cancel",
}


def is_docstring(node, parents):
	parent = parents.get(id(node))
	if not isinstance(parent, ast.Expr):
		return False
	grand = parents.get(id(parent))
	return isinstance(grand, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))


def inside_log(node, parents):
	cur = parents.get(id(node))
	while cur is not None:
		if isinstance(cur, ast.Call):
			f = cur.func
			if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "log":
				return True
		cur = parents.get(id(cur))
	return False


def context_allows(node, parents):
	"""Walk up: the nearest Call or assignment decides whether this is display text."""
	cur = parents.get(id(node))
	steps = 0
	while cur is not None and steps < 6:
		steps += 1
		if isinstance(cur, ast.keyword):
			if cur.arg in SKIP_KWARGS:
				return False
			cur = parents.get(id(cur))
			continue
		if isinstance(cur, ast.Dict):
			# only values count, never keys
			for k, v in zip(cur.keys, cur.values):
				if v is not None and id(v) == id(node) and k is not None:
					return False
			return False
		if isinstance(cur, ast.Compare):
			return False
		if isinstance(cur, ast.Subscript):
			return False
		if isinstance(cur, ast.Call):
			f = cur.func
			name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
			if name == "_":
				return False
			if name in DISPLAY_FUNCS:
				for kw in cur.keywords:
					if kw.value is not None and id(kw.value) == id(node) and kw.arg in SKIP_KWARGS:
						return False
				return True
			return False
		if isinstance(cur, ast.Return):
			return True
		if isinstance(cur, ast.Assign):
			for target in cur.targets:
				tname = target.attr if isinstance(target, ast.Attribute) else (target.id if isinstance(target, ast.Name) else "")
				if NAME_HINTS.search(tname or ""):
					return True
			return False
		if isinstance(cur, (ast.Tuple, ast.List, ast.BinOp, ast.JoinedStr, ast.IfExp)):
			cur = parents.get(id(cur))
			continue
		return False
	return False


def transform(path):
	src = io.open(path, encoding="utf-8").read()
	tree = ast.parse(src)
	parents = {}
	for node in ast.walk(tree):
		for child in ast.iter_child_nodes(node):
			parents[id(child)] = node
	lines = src.splitlines(keepends=True)
	# offsets
	def offset(lineno, col):
		return sum(len(l) for l in lines[: lineno - 1]) + col
	targets = []
	for node in ast.walk(tree):
		if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
			continue
		text = node.value
		if not text.strip():
			continue
		if is_docstring(node, parents) or inside_log(node, parents):
			continue
		if TECH.match(text) and text not in ALLOW_SHORT:
			continue
		if len(text) < 3:
			continue
		if not re.search(r"[A-Za-z\u0600-\u06FF]", text):
			continue
		if not context_allows(node, parents):
			continue
		targets.append(node)
	# replace from the end so offsets stay valid
	out = src
	done = []
	for node in sorted(targets, key=lambda n: (n.lineno, n.col_offset), reverse=True):
		start = offset(node.lineno, node.col_offset)
		end = offset(node.end_lineno, node.end_col_offset)
		segment = src[start:end]
		out = out[:start] + "_(" + segment + ")" + out[end:]
		done.append(segment)
	io.open(path, "w", encoding="utf-8").write(out)
	return done


if __name__ == "__main__":
	for path in sys.argv[1:]:
		wrapped = transform(path)
		print("== %s: %d strings" % (path, len(wrapped)))
		for seg in sorted(set(wrapped)):
			print("   ", seg.replace("\n", " ")[:140])
