"""A GDScript 4 tokenizer: enough of the lexical grammar to tell code from comments and strings.

Token kinds: IDENT, STRING (value = decoded contents, prefix in "", "r", "&", "^"), NUMBER,
NODEPATH ($Node/Path, $"path", %Unique), ANNOTATION (@export...), OP (one punctuation character),
NEWLINE, COMMENT (value = the text after the first '#', so a doc comment's value starts with '#').
Line continuations produce no tokens; code analysis skips COMMENT and NEWLINE tokens. Errors (an unterminated string) end the
string at end of file rather than raising: the audit must never stop on one odd file."""
from dataclasses import dataclass

KEYWORDS = frozenset("""
if elif else for while match when break continue pass return class class_name extends is in as self
super signal func static const enum var breakpoint preload await yield assert void PI TAU INF NAN
and or not true false null
""".split())

_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v",
            '"': '"', "'": "'", "\\": "\\", "\n": ""}


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    prefix: str = ""


def _is_ident_start(ch):
    return ch == "_" or ch.isalpha()


def _is_ident_char(ch):
    return ch == "_" or ch.isalnum()


def tokenize(text):
    tokens = []
    i, n, line = 0, len(text), 1
    while i < n:
        ch = text[i]
        if ch == "\n":
            tokens.append(Token("NEWLINE", "\n", line))
            line += 1
            i += 1
        elif ch in " \t\r\f":
            i += 1
        elif ch == "\\" and text.startswith("\n", i + 1):  # line continuation
            line += 1
            i += 2
        elif ch == "\\" and text.startswith("\r\n", i + 1):
            line += 1
            i += 3
        elif ch == "#":
            j = i
            while j < n and text[j] != "\n":
                j += 1
            tokens.append(Token("COMMENT", text[i + 1:j].rstrip("\r"), line))
            i = j
        elif ch in "\"'" or (ch in "r&^" and i + 1 < n and text[i + 1] in "\"'"):
            prefix = "" if ch in "\"'" else ch
            start_line = line
            i, value, line = _read_string(text, i + len(prefix), line, raw=(prefix == "r"))
            tokens.append(Token("STRING", value, start_line, prefix))
        elif ch in "$%" and i + 1 < n and (text[i + 1] in "\"'" or _is_ident_start(text[i + 1])) \
                and (ch == "$" or not _ends_operand(tokens)):
            start_line = line
            if text[i + 1] in "\"'":
                i, value, line = _read_string(text, i + 1, line, raw=False)
            else:
                j = i + 1
                while j < n and (_is_ident_char(text[j]) or text[j] == "/"):
                    j += 1
                value, i = text[i + 1:j], j
            tokens.append(Token("NODEPATH", value, start_line, ch))
        elif ch == "@" and i + 1 < n and _is_ident_start(text[i + 1]):
            j = i + 1
            while j < n and _is_ident_char(text[j]):
                j += 1
            tokens.append(Token("ANNOTATION", text[i + 1:j], line))
            i = j
        elif ch.isdigit() or (ch == "." and i + 1 < n and text[i + 1].isdigit()):
            j = _read_number(text, i)
            tokens.append(Token("NUMBER", text[i:j], line))
            i = j
        elif _is_ident_start(ch):
            j = i + 1
            while j < n and _is_ident_char(text[j]):
                j += 1
            tokens.append(Token("IDENT", text[i:j], line))
            i = j
        else:
            tokens.append(Token("OP", ch, line))
            i += 1
    return tokens


def _ends_operand(tokens):
    """True when the previous token can end an expression, so a following % is the modulo operator
    (x %y) rather than a unique-node shorthand (%Name)."""
    for t in reversed(tokens):
        if t.kind in ("NEWLINE", "COMMENT"):
            continue
        if t.kind == "IDENT":
            return t.value not in KEYWORDS or t.value in ("self", "true", "false", "null", "PI", "TAU", "INF", "NAN")
        if t.kind == "OP":
            return t.value in ")]}"
        return t.kind in ("NUMBER", "STRING", "NODEPATH")
    return False


def _read_string(text, i, line, raw):
    """i points at the opening quote. Returns (index after the string, decoded value, line)."""
    n = len(text)
    quote = text[i]
    triple = text.startswith(quote * 3, i)
    delim = quote * 3 if triple else quote
    i += len(delim)
    out = []
    while i < n:
        if text.startswith(delim, i):
            return i + len(delim), "".join(out), line
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            nxt = text[i + 1]
            if nxt == "\n":
                line += 1
            # A backslash always keeps the next character from ending the string, even in a raw string.
            out.append(ch + nxt if raw else _ESCAPES.get(nxt, nxt))
            i += 2
            continue
        if ch == "\n":
            line += 1
            if not triple:  # an unterminated single-line string ends at the newline
                return i, "".join(out), line - 1
        out.append(ch)
        i += 1
    return i, "".join(out), line


def _read_number(text, i):
    n = len(text)
    if text.startswith(("0x", "0X", "0b", "0B"), i):
        j = i + 2
        while j < n and (text[j].isalnum() or text[j] == "_"):
            j += 1
        return j
    j = i
    while j < n and (text[j].isdigit() or text[j] == "_"):
        j += 1
    if j < n and text[j] == "." and not text.startswith("..", j):
        j += 1
        while j < n and (text[j].isdigit() or text[j] == "_"):
            j += 1
    if j < n and text[j] in "eE":
        k = j + 1
        if k < n and text[k] in "+-":
            k += 1
        if k < n and text[k].isdigit():
            j = k
            while j < n and (text[j].isdigit() or text[j] == "_"):
                j += 1
    return j
