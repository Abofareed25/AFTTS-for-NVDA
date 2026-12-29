import ast, io, json, os, sys

def collect(path):
	src = io.open(path, encoding="utf-8").read()
	tree = ast.parse(src)
	out = []
	for node in ast.walk(tree):
		if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_":
			if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
				out.append((node.args[0].value, node.lineno))
	return out

def main(root):
	found = {}
	for dirpath, dirnames, filenames in os.walk(root):
		if "vendor" in dirpath:
			continue
		for name in sorted(filenames):
			if not name.endswith(".py"):
				continue
			path = os.path.join(dirpath, name)
			for text, line in collect(path):
				found.setdefault(text, []).append("%s:%d" % (os.path.relpath(path, root), line))
	return found

if __name__ == "__main__":
	found = main(sys.argv[1])
	print(json.dumps(found, ensure_ascii=False, indent=1))
	print("TOTAL", len(found), file=sys.stderr)
