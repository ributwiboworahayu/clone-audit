#!/usr/bin/env python3
"""
4-Level Duplicate Code Detector (Surpasses JetBrains DuplicatesFinder).

Detects:
  - TYPE-1 : Exact copy-paste clones
  - TYPE-2 : Parameterized / renamed-identifier & literal clones (JetBrains parity,
             statement-anchored so shifted windows are never missed)
  - TYPE-3 : Gapped / near-miss / reordered clones (gap-bridging + function-level
             canonical statement-shingle LCS similarity)
  - TYPE-4 : Semantic / behavioral clone candidates (different syntax/structure,
             same domain call-chain & control-flow skeleton for AI verification)

Supports Rust (.rs), PHP (.php & Livewire .blade.php), TypeScript/JavaScript
(.ts/.tsx/.js/.jsx), Go (.go), and Python (.py) with zero external dependencies.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

KEYWORDS: Dict[str, Set[str]] = {
    "rs": {
        "as", "async", "await", "break", "const", "continue", "crate", "dyn",
        "else", "enum", "extern", "false", "fn", "for", "if", "impl", "in",
        "let", "loop", "match", "mod", "move", "mut", "pub", "ref", "return",
        "self", "Self", "static", "struct", "super", "trait", "true", "type",
        "unsafe", "use", "where", "while", "Ok", "Err", "Some", "None",
    },
    "php": {
        "abstract", "and", "array", "as", "break", "callable", "case", "catch",
        "class", "clone", "const", "continue", "declare", "default", "do",
        "echo", "else", "elseif", "empty", "enum", "extends", "false", "final",
        "finally", "fn", "for", "foreach", "function", "global", "if",
        "implements", "include", "instanceof", "interface", "isset", "list",
        "match", "namespace", "new", "null", "or", "private", "protected",
        "public", "readonly", "require", "return", "static", "switch", "throw",
        "trait", "true", "try", "unset", "use", "var", "while", "yield",
    },
    "ts": {
        "as", "async", "await", "break", "case", "catch", "class", "const",
        "continue", "default", "delete", "do", "else", "enum", "export",
        "extends", "false", "finally", "for", "from", "function", "if",
        "implements", "import", "in", "instanceof", "interface", "let", "new",
        "null", "of", "private", "protected", "public", "readonly", "return",
        "static", "super", "switch", "this", "throw", "true", "try", "type",
        "typeof", "undefined", "var", "void", "while", "yield",
    },
    "go": {
        "break", "case", "chan", "const", "continue", "default", "defer",
        "else", "fallthrough", "false", "for", "func", "go", "goto", "if",
        "import", "interface", "map", "nil", "package", "range", "return",
        "select", "struct", "switch", "true", "type", "var",
    },
    "py": {
        "False", "None", "True", "and", "as", "assert", "async", "await",
        "break", "class", "continue", "def", "del", "elif", "else", "except",
        "finally", "for", "from", "global", "if", "import", "in", "is",
        "lambda", "nonlocal", "not", "or", "pass", "raise", "return", "try",
        "while", "with", "yield",
    },
    "java": {
        "abstract", "assert", "boolean", "break", "byte", "case", "catch",
        "char", "class", "const", "continue", "default", "do", "double", "else",
        "enum", "extends", "false", "final", "finally", "float", "for", "if",
        "implements", "import", "instanceof", "int", "interface", "long", "new",
        "null", "package", "private", "protected", "public", "record", "return",
        "sealed", "short", "static", "super", "switch", "this", "throw",
        "throws", "true", "try", "var", "void", "while", "yield",
    },
    "kt": {
        "as", "break", "class", "continue", "data", "do", "else", "enum",
        "false", "for", "fun", "if", "in", "interface", "is", "null", "object",
        "override", "package", "private", "protected", "public", "return",
        "sealed", "super", "suspend", "this", "throw", "true", "try", "val",
        "var", "when", "while",
    },
    "c": {
        "auto", "bool", "break", "case", "catch", "char", "class", "const",
        "constexpr", "continue", "default", "delete", "do", "double", "else",
        "enum", "extern", "false", "float", "for", "if", "inline", "int",
        "long", "namespace", "new", "nullptr", "private", "protected", "public",
        "return", "short", "signed", "sizeof", "static", "struct", "switch",
        "template", "this", "throw", "true", "try", "typedef", "typename",
        "union", "unsigned", "using", "virtual", "void", "volatile", "while",
    },
    "cs": {
        "abstract", "as", "async", "await", "base", "bool", "break", "byte",
        "case", "catch", "char", "class", "const", "continue", "decimal",
        "default", "do", "double", "else", "enum", "false", "finally", "float",
        "for", "foreach", "if", "in", "int", "interface", "internal", "is",
        "lock", "long", "namespace", "new", "null", "object", "override",
        "private", "protected", "public", "readonly", "record", "ref", "return",
        "sealed", "short", "static", "string", "struct", "switch", "this",
        "throw", "true", "try", "typeof", "using", "var", "virtual", "void",
        "while",
    },
    "swift": {
        "actor", "as", "async", "await", "break", "case", "catch", "class",
        "continue", "default", "defer", "do", "else", "enum", "extension",
        "false", "for", "func", "guard", "if", "import", "in", "init",
        "internal", "is", "let", "nil", "private", "protocol", "public",
        "repeat", "return", "self", "static", "struct", "super", "switch",
        "throw", "throws", "true", "try", "var", "where", "while",
    },
    "dart": {
        "abstract", "as", "assert", "async", "await", "break", "case", "catch",
        "class", "const", "continue", "default", "do", "else", "enum",
        "extends", "false", "final", "finally", "for", "if", "implements",
        "import", "in", "is", "late", "mixin", "new", "null", "on", "override",
        "required", "rethrow", "return", "sealed", "static", "super", "switch",
        "this", "throw", "true", "try", "var", "void", "while", "with", "yield",
    },
    "rb": {
        "and", "begin", "break", "case", "class", "def", "do", "else", "elsif",
        "end", "ensure", "false", "for", "if", "in", "module", "next", "nil",
        "not", "or", "redo", "rescue", "retry", "return", "self", "super",
        "then", "true", "undef", "unless", "until", "when", "while", "yield",
    },
}

GENERIC_CALLS: Set[str] = {
    "unwrap", "unwrap_or", "unwrap_or_default", "unwrap_or_else", "expect",
    "clone", "to_string", "to_owned", "as_str", "as_ref", "as_mut", "as_deref",
    "into", "from", "try_from", "try_into", "default", "new", "len", "is_empty",
    "is_some", "is_none", "is_ok", "is_err", "ok", "err", "ok_or", "ok_or_else",
    "map", "map_err", "and_then", "filter", "collect", "iter", "into_iter",
    "push", "pop", "insert", "remove", "get", "set", "contains", "trim",
    "to_lowercase", "to_uppercase", "to_ascii_uppercase", "to_ascii_lowercase",
    "format", "vec", "json", "assert", "assert_eq", "assert_ne", "println",
    "eprintln", "dbg", "todo", "unreachable", "count", "strlen", "strtolower",
    "strtoupper", "array_map", "array_filter", "array_values", "array_keys",
    "implode", "explode", "sprintf", "in_array", "is_array", "is_string",
    "is_int", "is_bool", "is_null", "empty", "isset", "unset", "append",
    "extend", "keys", "values", "items", "join", "split", "replace", "strip",
    "lower", "upper", "range", "enumerate", "sorted", "list", "dict", "str",
    "int", "float", "bool", "print", "typeof", "log", "warn", "error",
}

EXT_TO_LANG: Dict[str, str] = {
    ".rs": "rs",
    ".php": "php",
    ".ts": "ts",
    ".tsx": "ts",
    ".js": "ts",
    ".jsx": "ts",
    ".mjs": "ts",
    ".cjs": "ts",
    ".go": "go",
    ".py": "py",
    ".java": "java",
    ".kt": "kt",
    ".kts": "kt",
    ".c": "c",
    ".h": "c",
    ".cc": "c",
    ".cpp": "c",
    ".hpp": "c",
    ".cs": "cs",
    ".swift": "swift",
    ".dart": "dart",
    ".rb": "rb",
}

SKIP_DIRS: Set[str] = {
    ".git", "target", "node_modules", "vendor", "dist", "build", ".next",
    "__pycache__", ".venv", "venv", "storage", "bootstrap", "Stubs",
}

TOKEN_RE = re.compile(
    r"""
    (?P<str_dq>"(?:\\.|[^"\\])*")
    |(?P<str_sq>'(?:\\.|[^'\\])*')
    |(?P<num>\b0[xX][0-9a-fA-F_]+\b|\b\d[\d_]*(?:\.[\d_]+)?\b)
    |(?P<ident>\$?[A-Za-z_][A-Za-z0-9_]*)
    |(?P<op>::|->|=>|==|!=|<=|>=|&&|\|\||\.\.=|\.\.|\?\?|[{}()\[\];,.:?+\-*/%&|^!<>=@~])
    """,
    re.VERBOSE,
)

IMPORT_LINE_RE = re.compile(
    r"^\s*(?:use\s+|pub\s+use\s+|import\s+|from\s+\S+\s+import\s+|require(?:_once)?\s*\(|include(?:_once)?\s*\(|namespace\s+)"
)
CONST_DECL_RE = re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?const\s+[A-Z0-9_]+\s*:")
FUNC_DEF_RES: Dict[str, re.Pattern] = {
    "rs": re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+([A-Za-z_][A-Za-z0-9_]*)"),
    "php": re.compile(r"^\s*(?:(?:public|protected|private|static|final|abstract)\s+)*function\s+([A-Za-z_][A-Za-z0-9_]*)"),
    "ts": re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\s+([A-Za-z_][A-Za-z0-9_]*)|(?:public|private|protected|static|async)?\s*([A-Za-z_][A-Za-z0-9_]*)\s*\([^)]*\)\s*(?::[^{]+)?\{)"),
    "go": re.compile(r"^\s*func\s+(?:\([^)]*\)\s*)?([A-Za-z_][A-Za-z0-9_]*)"),
    "py": re.compile(r"^(\s*)(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)"),
    "java": re.compile(r"^\s*(?:(?:public|protected|private|static|final|synchronized|abstract)\s+)+[\w<>\[\], ?]+\s+([A-Za-z_][A-Za-z0-9_]*)\s*\("),
    "kt": re.compile(r"^\s*(?:(?:public|private|protected|internal|override|suspend|inline)\s+)*fun\s+(?:<[^>]+>\s*)?(?:[\w.]+\.)?([A-Za-z_][A-Za-z0-9_]*)"),
    "c": re.compile(r"^\s*(?:(?:static|inline|virtual|const|unsigned|signed)\s+)*[\w:*&<>]+\s+([A-Za-z_][A-Za-z0-9_]*)\s*\("),
    "cs": re.compile(r"^\s*(?:(?:public|protected|private|internal|static|virtual|override|async|sealed)\s+)+[\w<>\[\], ?]+\s+([A-Za-z_][A-Za-z0-9_]*)\s*\("),
    "swift": re.compile(r"^\s*(?:(?:public|private|fileprivate|internal|open|static|class|override|mutating)\s+)*func\s+([A-Za-z_][A-Za-z0-9_]*)"),
    "dart": re.compile(r"^\s*(?:static\s+)?(?:[\w<>?]+\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\([^)]*\)\s*(?:async\s*)?\{"),
    "rb": re.compile(r"^(\s*)def\s+(?:self\.)?([A-Za-z_][A-Za-z0-9_?!]*)"),
}


@dataclass(frozen=True)
class Token:
    kind: str  # "KW", "ID", "LIT", "OP"
    raw: str
    line: int


@dataclass
class FuncUnit:
    file_idx: int
    file_path: str
    lang: str
    name: str
    start_line: int
    end_line: int
    tok_start: int
    tok_end: int
    stmt_hashes: List[str]
    calls: Set[str]
    cf_sig: List[str]


@dataclass
class FileTokens:
    path: str
    lang: str
    tokens: List[Token]
    stmt_starts: List[int]
    funcs: List[FuncUnit]


def extract_blade_php(source: str) -> str:
    """Keep only <?php ... ?> blocks from .blade.php while preserving exact line numbers."""
    out: List[str] = []
    pos = 0
    for m in re.finditer(r"<\?php(.*?)\?>", source, flags=re.DOTALL):
        before = source[pos : m.start()]
        out.append("\n" * before.count("\n"))
        out.append(m.group(1))
        pos = m.end()
    out.append("\n" * source[pos:].count("\n"))
    return "".join(out)


def strip_comments_preserve_lines(source: str, lang: str) -> str:
    """Replace comments with spaces while preserving exact line numbers."""
    out: List[str] = []
    i = 0
    n = len(source)
    in_dq = False
    in_sq = False
    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""

        if in_dq:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt)
                i += 2
                continue
            if ch == '"':
                in_dq = False
            i += 1
            continue

        if in_sq:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt)
                i += 2
                continue
            if ch == "'":
                in_sq = False
            i += 1
            continue

        if ch == '"':
            in_dq = True
            out.append(ch)
            i += 1
            continue

        if ch == "'" and lang != "rs":
            in_sq = True
            out.append(ch)
            i += 1
            continue

        if (lang in ("py", "rb") and ch == "#") or (lang not in ("py", "rb") and ch == "/" and nxt == "/"):
            while i < n and source[i] != "\n":
                i += 1
            continue

        if lang not in ("py", "rb") and ch == "/" and nxt == "*":
            i += 2
            while i < n:
                if source[i] == "*" and i + 1 < n and source[i + 1] == "/":
                    i += 2
                    break
                if source[i] == "\n":
                    out.append("\n")
                i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out)


def canonicalize_statement(tokens: Sequence[Token]) -> Optional[str]:
    """Normalize a single statement into a Baker-canonical hash (returns None if trivial)."""
    if len(tokens) < 3:
        return None
    id_map: Dict[str, str] = {}
    parts: List[str] = []
    meaningful = 0
    for tok in tokens:
        if tok.kind == "ID":
            sym = id_map.get(tok.raw)
            if sym is None:
                sym = f"V{len(id_map)}"
                id_map[tok.raw] = sym
            parts.append(sym)
            meaningful += 1
        elif tok.kind == "LIT":
            parts.append(tok.raw)
        else:
            parts.append(tok.raw)
            if tok.kind == "KW":
                meaningful += 1
    if meaningful < 2:
        return None
    return hashlib.blake2b(" ".join(parts).encode("utf-8"), digest_size=8).hexdigest()


def extract_func_metadata(
    file_idx: int,
    path_str: str,
    lang: str,
    lines: Sequence[str],
    tokens: Sequence[Token],
    min_lines: int,
) -> List[FuncUnit]:
    """Extract function/method boundaries, canonical statement hashes, calls, and CF skeleton."""
    pattern = FUNC_DEF_RES.get(lang)
    if not pattern or not tokens:
        return []

    # Map line -> first/last token index
    line_first_tok: Dict[int, int] = {}
    line_last_tok: Dict[int, int] = {}
    for idx, tok in enumerate(tokens):
        if tok.line not in line_first_tok:
            line_first_tok[tok.line] = idx
        line_last_tok[tok.line] = idx

    spans: List[Tuple[str, int, int]] = []
    n_lines = len(lines)

    if lang in ("py", "rb"):
        for i, line in enumerate(lines):
            m = pattern.match(line)
            if not m:
                continue
            indent = len(m.group(1))
            name = m.group(2)
            end = i + 1
            while end < n_lines:
                cur = lines[end]
                if cur.strip() and (len(cur) - len(cur.lstrip())) <= indent:
                    if lang == "rb" and cur.strip() == "end":
                        end += 1
                    break
                end += 1
            if end - i >= min_lines:
                spans.append((name, i + 1, end))
    else:
        for i, line in enumerate(lines):
            m = pattern.match(line)
            if not m:
                continue
            name = next((g for g in m.groups() if g), None)
            if not name:
                continue
            # Find opening '{' from this line onward (within 10 lines for multi-line sigs)
            start_tok = None
            for ln in range(i + 1, min(i + 12, n_lines + 1)):
                if ln in line_first_tok:
                    start_tok = line_first_tok[ln]
                    break
            if start_tok is None:
                continue
            depth = 0
            opened = False
            end_line = i + 1
            for ti in range(start_tok, len(tokens)):
                raw = tokens[ti].raw
                if raw == "{":
                    depth += 1
                    opened = True
                elif raw == "}":
                    depth -= 1
                    if opened and depth == 0:
                        end_line = tokens[ti].line
                        break
                elif raw == ";" and not opened:
                    # Trait method declaration without body
                    break
            if opened and end_line - (i + 1) + 1 >= min_lines:
                spans.append((name, i + 1, end_line))

    funcs: List[FuncUnit] = []
    for name, s_line, e_line in spans:
        # Find token range
        t_start = next((line_first_tok[l] for l in range(s_line, e_line + 1) if l in line_first_tok), None)
        t_end = next((line_last_tok[l] for l in range(e_line, s_line - 1, -1) if l in line_last_tok), None)
        if t_start is None or t_end is None or t_end <= t_start:
            continue

        ftoks = tokens[t_start : t_end + 1]

        # Build canonical statement hashes (split on ';', '{', '}' or newline for Python)
        stmt_hashes: List[str] = []
        buf: List[Token] = []
        prev_line = ftoks[0].line
        for tok in ftoks:
            if lang == "py" and tok.line != prev_line and buf:
                h = canonicalize_statement(buf)
                if h:
                    stmt_hashes.append(h)
                buf = []
            prev_line = tok.line
            if tok.raw in (";", "{", "}"):
                h = canonicalize_statement(buf)
                if h:
                    stmt_hashes.append(h)
                buf = []
            else:
                buf.append(tok)
        if buf:
            h = canonicalize_statement(buf)
            if h:
                stmt_hashes.append(h)

        # Build behavioral fingerprint: domain calls + control-flow skeleton
        calls: Set[str] = set()
        cf_sig: List[str] = []
        for idx in range(len(ftoks)):
            tok = ftoks[idx]
            nxt = ftoks[idx + 1].raw if idx + 1 < len(ftoks) else ""
            if tok.kind == "ID" and nxt == "(":
                cname = tok.raw.lstrip("$")
                if len(cname) >= 3 and cname not in GENERIC_CALLS and cname != name:
                    calls.add(cname)
            elif tok.kind == "KW":
                if tok.raw in ("if", "else", "elseif"):
                    cf_sig.append("IF")
                elif tok.raw in ("match", "switch"):
                    cf_sig.append("MATCH")
                elif tok.raw in ("for", "foreach", "while", "loop"):
                    cf_sig.append("LOOP")
                elif tok.raw in ("return", "throw", "raise"):
                    cf_sig.append("RET")
                elif tok.raw == "await":
                    cf_sig.append("AWAIT")
                elif tok.raw == "Err":
                    cf_sig.append("ERR")
            elif tok.raw == "?":
                cf_sig.append("TRY")

        funcs.append(
            FuncUnit(
                file_idx=file_idx,
                file_path=path_str,
                lang=lang,
                name=name,
                start_line=s_line,
                end_line=e_line,
                tok_start=t_start,
                tok_end=t_end,
                stmt_hashes=stmt_hashes,
                calls=calls,
                cf_sig=cf_sig,
            )
        )

    return funcs


def tokenize_file(
    file_idx: int, path: Path, lang: str, prod_only: bool, min_lines: int
) -> FileTokens:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return FileTokens(str(path), lang, [], [], [])

    if path.name.endswith(".blade.php"):
        text = extract_blade_php(text)

    if prod_only and lang == "rs":
        m = re.search(r"(?m)^\s*#\[cfg\(test\)\]\s*\n\s*mod\s+tests\b", text)
        if m:
            text = text[: m.start()]

    cleaned = strip_comments_preserve_lines(text, lang)
    kw_set = KEYWORDS.get(lang, set())
    tokens: List[Token] = []
    stmt_starts: List[int] = []
    lines = cleaned.splitlines()
    at_stmt_start = True

    for line_no, line in enumerate(lines, start=1):
        if IMPORT_LINE_RE.match(line) or CONST_DECL_RE.match(line):
            continue
        first_on_line = True
        for m in TOKEN_RE.finditer(line):
            kind = m.lastgroup
            raw = m.group()
            tok_idx = len(tokens)
            if at_stmt_start or (lang in ("py", "rb", "go", "kt", "swift") and first_on_line and raw not in ("}", ")", "]", ";", ",")):
                if not stmt_starts or stmt_starts[-1] != tok_idx:
                    stmt_starts.append(tok_idx)
                at_stmt_start = False
            first_on_line = False

            if kind in ("str_dq", "str_sq"):
                tokens.append(Token("LIT", "$STR", line_no))
            elif kind == "num":
                tokens.append(Token("LIT", "$NUM", line_no))
            elif kind == "ident":
                if raw in kw_set:
                    tokens.append(Token("KW", raw, line_no))
                else:
                    tokens.append(Token("ID", raw, line_no))
            else:
                tokens.append(Token("OP", raw, line_no))
                if raw in (";", "{", "}"):
                    at_stmt_start = True

    funcs = extract_func_metadata(file_idx, str(path), lang, lines, tokens, min_lines)
    return FileTokens(str(path), lang, tokens, stmt_starts, funcs)


def canonicalize_window(tokens: Sequence[Token], start: int, length: int) -> Tuple[str, bool]:
    """Canonicalize a token slice via Baker's positional identifier renaming."""
    id_map: Dict[str, str] = {}
    parts: List[str] = []
    kw_or_op = 0
    for tok in tokens[start : start + length]:
        if tok.kind == "ID":
            sym = id_map.get(tok.raw)
            if sym is None:
                sym = f"V{len(id_map)}"
                id_map[tok.raw] = sym
            parts.append(sym)
        elif tok.kind == "LIT":
            parts.append(tok.raw)
        else:
            kw_or_op += 1
            parts.append(tok.raw)
    digest = hashlib.blake2b(" ".join(parts).encode("utf-8"), digest_size=12).hexdigest()
    return digest, kw_or_op >= max(6, length // 4)


def extend_match(
    t1: Sequence[Token], s1: int, t2: Sequence[Token], s2: int, min_tokens: int
) -> Tuple[int, bool]:
    """Extend a Type-2 parameterized match greedily; return (token_len, is_exact_type1)."""
    id_map1: Dict[str, int] = {}
    id_map2: Dict[str, int] = {}
    exact = True
    i = 0
    limit = min(len(t1) - s1, len(t2) - s2)

    while i < limit:
        a = t1[s1 + i]
        b = t2[s2 + i]
        if a.kind != b.kind:
            break
        if a.kind == "ID":
            if a.raw != b.raw:
                exact = False
            ia = id_map1.get(a.raw)
            ib = id_map2.get(b.raw)
            if ia != ib:
                break
            if ia is None:
                idx = len(id_map1)
                id_map1[a.raw] = idx
                id_map2[b.raw] = idx
        elif a.kind == "LIT":
            if a.raw != b.raw:
                exact = False
        else:
            if a.raw != b.raw:
                break
        i += 1

    return (i if i >= min_tokens else 0), exact


def get_git_changed_files(diff_ref: Optional[str]) -> Set[str]:
    """Return resolved paths of modified/untracked files from git."""
    changed: Set[str] = set()
    try:
        top = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL
        ).strip()
        cmds = (
            [["git", "diff", "--name-only", diff_ref]]
            if diff_ref and diff_ref != "WORKTREE"
            else [
                ["git", "diff", "--name-only"],
                ["git", "diff", "--cached", "--name-only"],
                ["git", "ls-files", "--others", "--exclude-standard"],
            ]
        )
        for cmd in cmds:
            out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
            for rel in out.splitlines():
                rel = rel.strip()
                if rel:
                    changed.add(str((Path(top) / rel).resolve()))
    except (subprocess.SubprocessError, OSError):
        pass
    return changed


def collect_files(targets: Sequence[str], prod_only: bool, min_lines: int) -> List[FileTokens]:
    raw_paths: List[Tuple[Path, str]] = []
    for target in targets:
        p = Path(target)
        if p.is_file():
            lang = EXT_TO_LANG.get(p.suffix.lower())
            if lang:
                raw_paths.append((p, lang))
            continue
        for root, dirs, filenames in os.walk(p):
            dirs[:] = [
                d for d in sorted(dirs)
                if d not in SKIP_DIRS and not (prod_only and d in ("tests", "test", "__tests__"))
            ]
            for name in sorted(filenames):
                fp = Path(root) / name
                lang = EXT_TO_LANG.get(fp.suffix.lower())
                if not lang:
                    continue
                if prod_only and (
                    name.endswith("_test.go")
                    or name.endswith(".test.ts")
                    or name.endswith(".spec.ts")
                    or name.endswith("Test.php")
                    or name == "tests.rs"
                ):
                    continue
                raw_paths.append((fp, lang))

    return [tokenize_file(idx, fp, lang, prod_only, min_lines) for idx, (fp, lang) in enumerate(raw_paths)]


def find_type12_clones(
    file_tokens: Sequence[FileTokens], min_lines: int, min_tokens: int
) -> List[dict]:
    """Pass 1: Statement-anchored Type-1 & Type-2 detector (zero shift-miss)."""
    by_lang: Dict[str, List[int]] = defaultdict(list)
    for idx, ft in enumerate(file_tokens):
        if len(ft.tokens) >= min_tokens:
            by_lang[ft.lang].append(idx)

    raw_clones: List[dict] = []

    for _lang, file_indices in by_lang.items():
        buckets: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
        for fi in file_indices:
            toks = file_tokens[fi].tokens
            max_start = len(toks) - min_tokens
            for s in file_tokens[fi].stmt_starts:
                if s > max_start:
                    break
                if toks[s + min_tokens - 1].line - toks[s].line + 1 < max(3, min_lines - 2):
                    continue
                digest, structured = canonicalize_window(toks, s, min_tokens)
                if structured:
                    buckets[digest].append((fi, s))

        seen_pairs: Set[Tuple[int, int, int, int]] = set()
        for occurrences in buckets.values():
            if len(occurrences) < 2 or len(occurrences) > 24:
                continue
            for idx_a in range(len(occurrences)):
                fi1, s1 = occurrences[idx_a]
                t1 = file_tokens[fi1].tokens
                for idx_b in range(idx_a + 1, len(occurrences)):
                    fi2, s2 = occurrences[idx_b]
                    if fi1 == fi2 and abs(s1 - s2) < min_tokens:
                        continue
                    t2 = file_tokens[fi2].tokens
                    match_len, exact = extend_match(t1, s1, t2, s2, min_tokens)
                    if match_len < min_tokens:
                        continue
                    l1_start = t1[s1].line
                    l1_end = t1[s1 + match_len - 1].line
                    l2_start = t2[s2].line
                    l2_end = t2[s2 + match_len - 1].line
                    lines1 = l1_end - l1_start + 1
                    lines2 = l2_end - l2_start + 1
                    if lines1 < min_lines or lines2 < min_lines:
                        continue
                    if fi1 == fi2 and l1_end >= l2_start and l2_end >= l1_start:
                        continue
                    key = (fi1, l1_start // 3, fi2, l2_start // 3)
                    if key in seen_pairs:
                        continue
                    seen_pairs.add(key)
                    raw_clones.append(
                        {
                            "type": "TYPE-1" if exact else "TYPE-2",
                            "similarity": 1.0,
                            "tokens": match_len,
                            "lines": min(lines1, lines2),
                            "a": {"file": file_tokens[fi1].path, "start": l1_start, "end": l1_end},
                            "b": {"file": file_tokens[fi2].path, "start": l2_start, "end": l2_end},
                        }
                    )

    return dedupe_clones(raw_clones)


def bridge_gapped_clones(clones: List[dict], max_gap_lines: int = 12) -> List[dict]:
    """Pass 2A: Merge nearby Type-1/2 clones in the same file pair into TYPE-3 gapped clones."""
    by_pair: Dict[Tuple[str, str], List[dict]] = defaultdict(list)
    for c in clones:
        by_pair[(c["a"]["file"], c["b"]["file"])].append(c)

    merged_all: List[dict] = []
    for _pair, group in by_pair.items():
        group.sort(key=lambda c: (c["a"]["start"], c["b"]["start"]))
        used = [False] * len(group)
        for i, base in enumerate(group):
            if used[i]:
                continue
            cur = {
                **base,
                "a": dict(base["a"]),
                "b": dict(base["b"]),
                "matched_lines": base["lines"],
            }
            used[i] = True
            for j in range(i + 1, len(group)):
                if used[j]:
                    continue
                nxt = group[j]
                gap_a = nxt["a"]["start"] - cur["a"]["end"]
                gap_b = nxt["b"]["start"] - cur["b"]["end"]
                if -2 <= gap_a <= max_gap_lines and -2 <= gap_b <= max_gap_lines:
                    # Avoid self-overlap when same file
                    if cur["a"]["file"] == cur["b"]["file"] and nxt["a"]["end"] >= cur["b"]["start"]:
                        continue
                    cur["a"]["end"] = max(cur["a"]["end"], nxt["a"]["end"])
                    cur["b"]["end"] = max(cur["b"]["end"], nxt["b"]["end"])
                    cur["tokens"] += nxt["tokens"]
                    cur["matched_lines"] += nxt["lines"]
                    total_span = max(
                        cur["a"]["end"] - cur["a"]["start"] + 1,
                        cur["b"]["end"] - cur["b"]["start"] + 1,
                    )
                    cur["lines"] = total_span
                    cur["similarity"] = round(min(0.99, cur["matched_lines"] / max(1, total_span)), 2)
                    cur["type"] = "TYPE-3"
                    cur["detail"] = "gapped structural clone"
                    used[j] = True
            cur.pop("matched_lines", None)
            merged_all.append(cur)

    return merged_all


def find_type3_func_clones(
    file_tokens: Sequence[FileTokens], min_lines: int, min_similarity: float
) -> List[dict]:
    """Pass 2B: Function-level canonical statement-shingle LCS similarity (catches reordered/gapped clones)."""
    by_lang: Dict[str, List[FuncUnit]] = defaultdict(list)
    for ft in file_tokens:
        for fn in ft.funcs:
            if len(fn.stmt_hashes) >= 4:
                by_lang[fn.lang].append(fn)

    clones: List[dict] = []
    for _lang, funcs in by_lang.items():
        shingle_index: Dict[Tuple[str, str], List[int]] = defaultdict(list)
        for fi, fn in enumerate(funcs):
            seen_shingles: Set[Tuple[str, str]] = set()
            for i in range(len(fn.stmt_hashes) - 1):
                sh = (fn.stmt_hashes[i], fn.stmt_hashes[i + 1])
                if sh not in seen_shingles:
                    seen_shingles.add(sh)
                    shingle_index[sh].append(fi)

        pair_hits: Dict[Tuple[int, int], int] = defaultdict(int)
        for postings in shingle_index.values():
            if len(postings) < 2 or len(postings) > 30:
                continue
            for i in range(len(postings)):
                for j in range(i + 1, len(postings)):
                    pair_hits[(postings[i], postings[j])] += 1

        for (i, j), hits in pair_hits.items():
            if hits < 2:
                continue
            fa, fb = funcs[i], funcs[j]
            if fa.file_path == fb.file_path and fa.end_line >= fb.start_line and fb.end_line >= fa.start_line:
                continue
            ratio = SequenceMatcher(None, fa.stmt_hashes, fb.stmt_hashes, autojunk=False).ratio()
            if ratio < min_similarity:
                continue
            span = min(fa.end_line - fa.start_line + 1, fb.end_line - fb.start_line + 1)
            if span < min_lines:
                continue
            clones.append(
                {
                    "type": "TYPE-3",
                    "similarity": round(ratio, 2),
                    "tokens": min(fa.tok_end - fa.tok_start, fb.tok_end - fb.tok_start),
                    "lines": span,
                    "detail": f"function near-miss ({fa.name} ~ {fb.name})",
                    "a": {"file": fa.file_path, "start": fa.start_line, "end": fa.end_line, "func": fa.name},
                    "b": {"file": fb.file_path, "start": fb.start_line, "end": fb.end_line, "func": fb.name},
                }
            )

    return clones


def find_type4_semantic_candidates(
    file_tokens: Sequence[FileTokens],
    existing_clones: Sequence[dict],
    min_lines: int,
) -> List[dict]:
    """Pass 3: Semantic/behavioral clone candidates (low syntax overlap, high call + CF overlap)."""
    by_lang: Dict[str, List[FuncUnit]] = defaultdict(list)
    for ft in file_tokens:
        for fn in ft.funcs:
            if (fn.end_line - fn.start_line + 1) >= max(min_lines, 10) and len(fn.calls) >= 3:
                by_lang[fn.lang].append(fn)

    existing_pairs: Set[Tuple[str, int, str, int]] = set()
    for c in existing_clones:
        existing_pairs.add((c["a"]["file"], c["a"]["start"] // 10, c["b"]["file"], c["b"]["start"] // 10))
        existing_pairs.add((c["b"]["file"], c["b"]["start"] // 10, c["a"]["file"], c["a"]["start"] // 10))

    candidates: List[dict] = []
    for _lang, funcs in by_lang.items():
        call_index: Dict[str, List[int]] = defaultdict(list)
        for idx, fn in enumerate(funcs):
            for c in fn.calls:
                call_index[c].append(idx)

        pair_shared: Dict[Tuple[int, int], int] = defaultdict(int)
        for postings in call_index.values():
            if len(postings) < 2 or len(postings) > 25:
                continue
            for i in range(len(postings)):
                for j in range(i + 1, len(postings)):
                    pair_shared[(postings[i], postings[j])] += 1

        for (i, j), shared_cnt in pair_shared.items():
            if shared_cnt < 3:
                continue
            fa, fb = funcs[i], funcs[j]
            if fa.file_path == fb.file_path and fa.end_line >= fb.start_line and fb.end_line >= fa.start_line:
                continue
            if (fa.file_path, fa.start_line // 10, fb.file_path, fb.start_line // 10) in existing_pairs:
                continue

            shared_calls = sorted(fa.calls & fb.calls)
            union_calls = len(fa.calls | fb.calls)
            call_jaccard = len(shared_calls) / max(1, union_calls)
            if call_jaccard < 0.45:
                continue

            cf_sim = SequenceMatcher(None, fa.cf_sig, fb.cf_sig, autojunk=False).ratio() if (fa.cf_sig and fb.cf_sig) else 0.0
            if cf_sim < 0.50:
                continue

            score = round(0.6 * call_jaccard + 0.4 * cf_sim, 2)
            span = min(fa.end_line - fa.start_line + 1, fb.end_line - fb.start_line + 1)
            candidates.append(
                {
                    "type": "TYPE-4",
                    "similarity": score,
                    "tokens": min(fa.tok_end - fa.tok_start, fb.tok_end - fb.tok_start),
                    "lines": span,
                    "detail": f"semantic candidate ({fa.name} ~ {fb.name}) | shared calls: {', '.join(shared_calls[:6])}",
                    "a": {"file": fa.file_path, "start": fa.start_line, "end": fa.end_line, "func": fa.name},
                    "b": {"file": fb.file_path, "start": fb.start_line, "end": fb.end_line, "func": fb.name},
                }
            )

    candidates.sort(key=lambda c: (c["similarity"], c["lines"]), reverse=True)
    return candidates


def dedupe_clones(raw_clones: List[dict]) -> List[dict]:
    """Sort largest/highest-similarity clones first and drop subsumed overlaps in O(N) per file-pair."""
    raw_clones.sort(key=lambda c: (c["lines"], c["tokens"], c["similarity"]), reverse=True)
    kept_by_pair: Dict[Tuple[str, str], List[dict]] = defaultdict(list)
    kept: List[dict] = []
    for c in raw_clones:
        fa, fb = c["a"]["file"], c["b"]["file"]
        pair_key = (fa, fb) if fa <= fb else (fb, fa)
        subsumed = False
        for k in kept_by_pair[pair_key]:
            same_order = (
                fa == k["a"]["file"]
                and fb == k["b"]["file"]
                and c["a"]["start"] >= k["a"]["start"] - 3
                and c["a"]["end"] <= k["a"]["end"] + 3
                and c["b"]["start"] >= k["b"]["start"] - 3
                and c["b"]["end"] <= k["b"]["end"] + 3
            )
            swapped_order = (
                fa == k["b"]["file"]
                and fb == k["a"]["file"]
                and c["a"]["start"] >= k["b"]["start"] - 3
                and c["a"]["end"] <= k["b"]["end"] + 3
                and c["b"]["start"] >= k["a"]["start"] - 3
                and c["b"]["end"] <= k["a"]["end"] + 3
            )
            if same_order or swapped_order:
                subsumed = True
                break
        if not subsumed:
            kept_by_pair[pair_key].append(c)
            kept.append(c)
    return kept


def main() -> int:
    parser = argparse.ArgumentParser(
        description="4-Level Duplicate Code Detector (Type-1/2/3/4, surpasses JetBrains DuplicatesFinder)"
    )
    parser.add_argument("paths", nargs="+", help="Files or directories to scan")
    parser.add_argument("--min-lines", type=int, default=6, help="Minimum cloned lines (default: 6)")
    parser.add_argument("--min-tokens", type=int, default=28, help="Minimum cloned tokens (default: 28)")
    parser.add_argument("--min-similarity", type=float, default=0.68, help="Min Type-3 similarity (default: 0.68)")
    parser.add_argument("--prod-only", action="store_true", help="Exclude test files & Rust #[cfg(test)] mod tests")
    parser.add_argument("--no-type3", action="store_true", help="Disable Type-3 gapped/near-miss detection")
    parser.add_argument("--semantic", action="store_true", help="Enable Type-4 semantic/behavioral clone candidates")
    parser.add_argument(
        "--diff",
        nargs="?",
        const="WORKTREE",
        default=None,
        help="Only report clones touching changed git files (optional git ref, e.g. --diff main)",
    )
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--max-results", type=int, default=50, help="Max clones to print (default: 50)")
    args = parser.parse_args()

    file_tokens = collect_files(args.paths, args.prod_only, args.min_lines)
    clones = find_type12_clones(file_tokens, args.min_lines, args.min_tokens)

    if not args.no_type3:
        clones = bridge_gapped_clones(clones)
        t3_funcs = find_type3_func_clones(file_tokens, args.min_lines, args.min_similarity)
        clones = dedupe_clones(clones + t3_funcs)

    if args.semantic:
        t4 = find_type4_semantic_candidates(file_tokens, clones, args.min_lines)
        clones = clones + t4

    if args.diff is not None:
        changed = get_git_changed_files(args.diff)
        clones = [
            c for c in clones
            if str(Path(c["a"]["file"]).resolve()) in changed
            or str(Path(c["b"]["file"]).resolve()) in changed
        ]

    counts = {
        "TYPE-1": sum(1 for c in clones if c["type"] == "TYPE-1"),
        "TYPE-2": sum(1 for c in clones if c["type"] == "TYPE-2"),
        "TYPE-3": sum(1 for c in clones if c["type"] == "TYPE-3"),
        "TYPE-4": sum(1 for c in clones if c["type"] == "TYPE-4"),
    }

    if args.format == "json":
        print(
            json.dumps(
                {
                    "files_scanned": len(file_tokens),
                    "total_clones": len(clones),
                    "counts": counts,
                    "clones": clones[: args.max_results],
                },
                indent=2,
            )
        )
        return 0

    print(
        f"Scanned {len(file_tokens)} files | Found {len(clones)} clones "
        f"(T1 exact: {counts['TYPE-1']}, T2 renamed: {counts['TYPE-2']}, "
        f"T3 gapped/near-miss: {counts['TYPE-3']}, T4 semantic: {counts['TYPE-4']})"
    )
    for idx, c in enumerate(clones[: args.max_results], start=1):
        sim_pct = int(round(c["similarity"] * 100))
        extra = f" — {c['detail']}" if c.get("detail") else ""
        print(
            f"[{idx:02d}] {c['type']} ({c['lines']} lines, ~{sim_pct}% sim{extra})\n"
            f"     A: {c['a']['file']}:{c['a']['start']}-{c['a']['end']}\n"
            f"     B: {c['b']['file']}:{c['b']['start']}-{c['b']['end']}"
        )
    if len(clones) > args.max_results:
        print(f"... and {len(clones) - args.max_results} more (use --max-results to view all)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
