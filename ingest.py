"""Incrementally index docs (*.md) and source code: only new, changed or deleted files are processed."""
import ast
import hashlib
import re
from pathlib import Path

from config import (CODE_DIR, CODE_EXTS, CODE_SKIP_DIRS, DOCS_DIR, MAX_CHUNK_CHARS,
                    MAX_CODE_FILE_BYTES, MAX_CODE_LINES)
from store import get_collection, get_model


def split_markdown(text):
    """Split on #/##/### headings (ignoring '#' inside code fences), keeping the heading path."""
    chunks, path, buf, in_code = [], [], [], False

    def flush():
        body = "\n".join(buf).strip()
        if body:
            chunks.append((" > ".join(path), body))
        buf.clear()

    for line in text.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        m = None if in_code else re.match(r"^(#{1,3})\s+(.*)", line)
        if m:
            flush()
            path[:] = path[: len(m.group(1)) - 1] + [m.group(2).strip()]
        else:
            buf.append(line)
    flush()
    return chunks


def window(body):
    if len(body) <= MAX_CHUNK_CHARS:
        return [body]
    parts, cur = [], ""
    for para in body.split("\n\n"):
        if cur and len(cur) + len(para) > MAX_CHUNK_CHARS:
            parts.append(cur.strip())
            cur = ""
        cur += para + "\n\n"
    if cur.strip():
        parts.append(cur.strip())
    return parts


def window_lines(lines, start, end, symbol):
    """Cut lines[start:end] into MAX_CODE_LINES blocks; returns (symbol, first, last, body)."""
    out = []
    for s in range(start, end, MAX_CODE_LINES):
        e = min(s + MAX_CODE_LINES, end)
        body = "\n".join(lines[s:e]).strip()
        if body:
            out.append((symbol, s + 1, e, body))
    return out


def split_python(text):
    """One chunk per function or method (named Class.method), plus the code between them."""
    tree = ast.parse(text)
    ranges = []

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                start = min([child.lineno] + [d.lineno for d in child.decorator_list])
                ranges.append((start - 1, child.end_lineno, prefix + child.name))
            elif isinstance(child, ast.ClassDef):
                visit(child, f"{prefix}{child.name}.")

    visit(tree, "")
    lines = text.splitlines()
    chunks, pos = [], 0
    for start, end, symbol in sorted(ranges):
        chunks += window_lines(lines, pos, start, "module/class level")
        chunks += window_lines(lines, start, end, symbol)
        pos = end
    return chunks + window_lines(lines, pos, len(lines), "module/class level")


def split_code(path, text):
    if path.suffix == ".py":
        try:
            return split_python(text)
        except SyntaxError:
            pass
    return window_lines(text.splitlines(), 0, len(text.splitlines()), path.name)


def find_code_files():
    root = Path(CODE_DIR)
    if not root.is_dir():
        return {}
    found = {}
    for f in sorted(root.rglob("*")):
        rel = f.relative_to(root)
        if (f.suffix not in CODE_EXTS or CODE_SKIP_DIRS & set(rel.parts) or not f.is_file()
                or f.stat().st_size > MAX_CODE_FILE_BYTES):
            continue
        found[f"code:{rel}"] = (f, hashlib.sha256(f.read_bytes()).hexdigest())
    return found


def main():
    root = Path(DOCS_DIR)
    current = {}
    for f in sorted(root.rglob("*.md")):
        current[str(f.relative_to(root))] = (f, hashlib.sha256(f.read_bytes()).hexdigest())
    current.update(find_code_files())

    col = get_collection()
    indexed = {m["source"]: m["file_hash"] for m in col.get(include=["metadatas"])["metadatas"]}

    stale = [s for s, h in indexed.items() if s not in current or current[s][1] != h]
    for s in stale:
        col.delete(where={"source": s})
    to_add = [s for s in current if s not in indexed or s in stale]
    print(f"{len(current)} files | {len(to_add)} to index | {len(stale)} removed/updated")
    if not to_add:
        return

    ids, texts, metas = [], [], []
    for source in to_add:
        path, file_hash = current[source]
        text = path.read_text(encoding="utf-8", errors="ignore")
        if source.startswith("code:"):
            for n, (symbol, first, last, body) in enumerate(split_code(path, text)):
                ids.append(f"{source}::{n}")
                texts.append(body)
                metas.append({"source": source, "section": f"{symbol} (lines {first}-{last})",
                              "doc_type": "code", "url": "", "file_hash": file_hash})
            continue
        url = (re.match(r"<!-- source: (.*?) -->", text) or [None, ""])[1]
        doc_type = Path(source).parts[0] if len(Path(source).parts) > 1 else "general"
        n = 0
        for section, body in split_markdown(text):
            for part in window(body):
                ids.append(f"{source}::{n}")
                texts.append(part)
                metas.append({"source": source, "section": section or path.stem,
                              "doc_type": doc_type, "url": url, "file_hash": file_hash})
                n += 1

    inputs = [f"{m['source']} | {m['section']}\n{t}" for m, t in zip(metas, texts)]
    embeddings = get_model().encode(inputs, normalize_embeddings=True, batch_size=32).tolist()
    for i in range(0, len(ids), 500):
        col.add(ids=ids[i:i + 500], documents=texts[i:i + 500],
                embeddings=embeddings[i:i + 500], metadatas=metas[i:i + 500])
    print(f"Indexed {len(ids)} chunks")


if __name__ == "__main__":
    main()
