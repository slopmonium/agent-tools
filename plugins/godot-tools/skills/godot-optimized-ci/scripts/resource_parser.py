"""Parser for Godot's text resource format (.tscn, .tres) and project.godot.

Produces sections: each has a header tag (gd_scene, ext_resource, sub_resource, node, resource,
or a project.godot section name), header attributes, and properties. Property values are kept as
tokens of the Variant text format, so callers can tell class names (Object(InputEventKey, ...),
type="Area2D") from text inside strings (text = "Area2D")."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class VToken:
    kind: str  # IDENT, STRING, NUMBER, OP
    value: str
    line: int


@dataclass
class Section:
    tag: str
    attrs: dict  # header attribute -> list of VToken
    line: int
    props: list = field(default_factory=list)  # (key, [VToken], line)

    def attr(self, name):
        """A header attribute as plain text (string contents, or the raw token)."""
        toks = self.attrs.get(name) or []
        return toks[0].value if toks else None


def tokenize_value(text, line=1):
    """Tokens of Variant text. Strings may be prefixed with & (StringName) or ^ (NodePath)."""
    out, i, n = [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
            i += 1
        elif ch.isspace():
            i += 1
        elif ch == '"' or (ch in "&^" and i + 1 < n and text[i + 1] == '"'):
            j = i + (1 if ch == '"' else 2)
            buf, start = [], line
            while j < n and text[j] != '"':
                if text[j] == "\\" and j + 1 < n:
                    nxt = text[j + 1]
                    buf.append({"n": "\n", "t": "\t", "r": "\r"}.get(nxt, nxt))
                    j += 2
                    continue
                if text[j] == "\n":
                    line += 1
                buf.append(text[j])
                j += 1
            out.append(VToken("STRING", "".join(buf), start))
            i = j + 1
        elif ch.isdigit() or (ch in "-." and i + 1 < n and text[i + 1].isdigit()):
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] in "._+-") and not (text[j] in "+-" and text[j - 1] not in "eE"):
                j += 1
            out.append(VToken("NUMBER", text[i:j], line))
            i = j
        elif ch == "_" or ch.isalpha():
            j = i + 1
            while j < n and (text[j] == "_" or text[j].isalnum()):
                j += 1
            out.append(VToken("IDENT", text[i:j], line))
            i = j
        else:
            out.append(VToken("OP", ch, line))
            i += 1
    return out


def _balance(text):
    """(bracket depth change, whether a string is left open) for one chunk of Variant text."""
    depth, in_str, i = 0, False, 0
    while i < len(text):
        ch = text[i]
        if in_str:
            if ch == "\\":
                i += 1
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        i += 1
    return depth, in_str


def parse(text):
    """Parse a whole file into a list of Sections. Properties before the first header (project.godot's
    config_version) go into a section with tag ''."""
    sections = [Section("", {}, 1)]
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        lineno = i + 1
        if not stripped or stripped.startswith(";"):
            i += 1
            continue
        if stripped.startswith("["):  # multi-line values are consumed whole, so this is always a header
            chunk, i = _gather(lines, i)
            sections.append(_parse_header(chunk.strip(), lineno))
            continue
        eq = _key_split(raw)
        if eq is None:
            i += 1  # not a property line: skip rather than fail
            continue
        key, rest = eq
        chunk, i = _gather(lines, i, rest)
        sections[-1].props.append((key, tokenize_value(chunk, lineno), lineno))
    return sections


def _gather(lines, i, first=None):
    """Join lines from i until brackets balance and no string is open. Returns (text, next index)."""
    parts = [lines[i] if first is None else first]
    depth, open_str = _balance(parts[0])
    i += 1
    while (depth > 0 or open_str) and i < len(lines):
        parts.append(lines[i])
        d, s = _balance(("\"" if open_str else "") + lines[i])
        depth += d
        open_str = s
        i += 1
    return "\n".join(parts), i


def _key_split(line):
    """'key = value' -> (key, value text). Keys may hold / : . and digits (theme_override_colors/x,
    0/0/physics_layer_0/polygon_0/points, input/ui_accept)."""
    if "=" not in line:
        return None
    key, _, rest = line.partition("=")
    key = key.strip()
    if not key or '"' in key or " " in key:
        return None
    return key, rest.strip()


def _parse_header(text, line):
    inner = text[1:-1] if text.endswith("]") else text[1:]
    toks = tokenize_value(inner, line)
    if not toks:
        return Section("", {}, line)
    tag = toks[0].value
    attrs, j = {}, 1
    # project.godot sections are bare names that may contain / or . (e.g. [editor_plugins])
    while j < len(toks):
        if toks[j].kind == "IDENT" and j + 1 < len(toks) and toks[j + 1].value == "=":
            name, j = toks[j].value, j + 2
            start, depth = j, 0
            while j < len(toks):
                v = toks[j].value
                if toks[j].kind == "OP" and v in "([{":
                    depth += 1
                elif toks[j].kind == "OP" and v in ")]}":
                    depth -= 1
                elif depth == 0 and toks[j].kind == "IDENT" and j + 1 < len(toks) and toks[j + 1].value == "=":
                    break
                j += 1
            attrs[name] = toks[start:j]
        else:
            j += 1
    if not attrs and len(toks) > 1:  # a project.godot section like [display] is one IDENT; keep odd ones whole
        tag = inner.strip()
    return Section(tag, attrs, line)
