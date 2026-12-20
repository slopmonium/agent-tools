"""Walks a Godot project and records what its files contain, with locations, without judging
it: identifiers used in code, types named by scenes and resources, member accesses, string literals,
names the project declares itself, settings, and asset files. feature_rules.py decides what the
facts mean against the engine's class model."""
import os
import re
from dataclasses import dataclass, field

import dynamic_sites
import gdscript_tokenizer as gd
import pins
import resource_parser as res

SKIP_DIRS = {".git", ".godot", ".import", "node_modules"}
TEXT_DATA_EXT = {".csv", ".po", ".pot"}  # translations: their text is shown in game
DECLARING = {"var", "const", "func", "signal", "class_name", "class", "enum"}


@dataclass(frozen=True)
class Where:
    path: str
    line: int

    def __str__(self):
        return f"{self.path}:{self.line}"


@dataclass
class ProjectFacts:
    # name -> [Where]: names in code positions (GDScript identifiers that aren't declarations or
    # member accesses), and type names from scenes/resources (type="X", Object(X, ...)).
    names: dict = field(default_factory=dict)
    # member name -> [Where]: identifiers right after a '.', or called/used bare (inherited members)
    members: dict = field(default_factory=dict)
    # (receiver, member) -> [Where]: Foo.bar in code
    pairs: dict = field(default_factory=dict)
    strings: list = field(default_factory=list)  # (text, Where): string literals in code and resources
    props: list = field(default_factory=list)  # (section type, key, value text, Where) from scenes/resources
    declared: set = field(default_factory=set)  # names the project declares (classes, vars, funcs...)
    settings: dict = field(default_factory=dict)  # "section/key" -> raw value text (project.godot)
    assets: dict = field(default_factory=dict)  # extension -> [relative path]
    translations: list = field(default_factory=list)  # (text, Where) from .csv/.po files
    lossless_imports: list = field(default_factory=list)  # .import files using lossless (WebP) compression
    gdextensions: list = field(default_factory=list)
    csharp: list = field(default_factory=list)
    pins: list = field(default_factory=list)  # (name, Where): from pin comments and build/keep.txt
    pin_errors: list = field(default_factory=list)  # (Where, what is wrong with the pin)
    dynamic_sites: list = field(default_factory=list)  # DynamicSite


@dataclass(frozen=True)
class DynamicSite:
    where: Where
    what: str
    pinned: bool
    hint: str = ""


def _add(d, key, where):
    d.setdefault(key, []).append(where)


def scan(root):
    facts = ProjectFacts()
    for path, rel in _walk(root):
        ext = os.path.splitext(path)[1].lower()
        facts.assets.setdefault(ext, []).append(rel)
        if ext in (".cs", ".csproj", ".sln"):
            facts.csharp.append(rel)
        elif ext == ".gdextension":
            facts.gdextensions.append(rel)
        elif ext == ".gd":
            scan_gdscript(_read(path), rel, facts)
        elif ext in (".tscn", ".tres") or os.path.basename(path) == "project.godot":
            scan_resource(_read(path), rel, facts)
        elif ext in TEXT_DATA_EXT:
            for n, line in enumerate(_read(path).split("\n"), 1):
                facts.translations.append((line, Where(rel, n)))
        elif ext == ".import" and re.search(r"(?m)^compress/mode=0\b", _read(path)):
            facts.lossless_imports.append(rel)
    keep = os.path.join(root, pins.KEEP_FILE)
    if os.path.isfile(keep):
        for name, line in pins.parse_keep_file(_read(keep)):
            if name.startswith("not a name"):
                facts.pin_errors.append((Where(pins.KEEP_FILE, line), name))
            else:
                facts.pins.append((name, Where(pins.KEEP_FILE, line)))
    return facts


def _walk(root):
    for d, dirs, files in os.walk(root):
        if os.path.exists(os.path.join(d, ".gdignore")):
            dirs[:] = []
            continue
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith("."))
        for f in sorted(files):
            path = os.path.join(d, f)
            yield path, os.path.relpath(path, root).replace(os.sep, "/")


def _read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def scan_gdscript(text, rel, facts, line_offset=0):
    all_toks = gd.tokenize(text)
    _scan_pins(all_toks, rel, facts, line_offset)
    toks = [t for t in all_toks if t.kind not in ("NEWLINE", "COMMENT")]
    declared_at = _declarations(toks)
    for i, t in enumerate(toks):
        where = Where(rel, t.line + line_offset)
        if t.kind == "STRING":
            facts.strings.append((t.value, where))
            continue
        if t.kind != "IDENT" or t.value in gd.KEYWORDS:
            continue
        if i in declared_at:
            facts.declared.add(t.value)
            continue
        prev = toks[i - 1] if i else None
        if prev is not None and prev.kind == "OP" and prev.value == "." and not _is_float_dot(toks, i - 1):
            _add(facts.members, t.value, where)
            recv = toks[i - 2] if i >= 2 else None
            if recv is not None and recv.kind == "IDENT":
                _add(facts.pairs, (recv.value, t.value), where)
            continue
        _add(facts.names, t.value, where)
        # A bare identifier can also be an inherited member (move_and_slide(), velocity, body_entered).
        _add(facts.members, t.value, where)


def _scan_pins(all_toks, rel, facts, line_offset):
    for line, parsed in pins.pin_comments(all_toks):
        where = Where(rel, line + line_offset)
        if isinstance(parsed, str):
            facts.pin_errors.append((where, parsed))
        else:
            facts.pins.extend((name, where) for name in parsed)
    covered = pins.covered_lines(all_toks)
    for site in dynamic_sites.find(all_toks):
        pinned = site.line in covered or site.statement_line in covered
        facts.dynamic_sites.append(DynamicSite(Where(rel, site.line + line_offset), site.what, pinned, site.hint))


def _is_float_dot(toks, i):
    return i > 0 and toks[i - 1].kind == "NUMBER"


def _declarations(toks):
    """Indexes of IDENT tokens that declare a name: after var/const/func/signal/class_name/class/enum,
    function and lambda parameters, for-loop variables, and enum members."""
    out = set()
    n = len(toks)
    for i, t in enumerate(toks):
        if t.kind != "IDENT":
            continue
        nxt = toks[i + 1] if i + 1 < n else None
        if t.value in DECLARING and nxt is not None and nxt.kind == "IDENT" and nxt.value not in gd.KEYWORDS:
            out.add(i + 1)
        if t.value == "for" and nxt is not None and nxt.kind == "IDENT":
            out.add(i + 1)
        if t.value == "func":
            j = i + 1 if nxt is not None and nxt.kind == "OP" else i + 2
            if j < n and toks[j].kind == "OP" and toks[j].value == "(":
                out |= _params(toks, j)
        if t.value == "enum":
            j = i + 1
            while j < n and not (toks[j].kind == "OP" and toks[j].value == "{"):
                j += 1
            out |= _list_heads(toks, j, "{", "}")
    return out


def _params(toks, open_i):
    return _list_heads(toks, open_i, "(", ")")


def _list_heads(toks, open_i, opener, closer):
    """Names at the start of each comma-separated item directly inside the bracket at open_i."""
    out, depth, expect = set(), 0, True
    for j in range(open_i, len(toks)):
        t = toks[j]
        if t.kind == "OP" and t.value in "([{":
            depth += 1
            if j == open_i:
                continue
        elif t.kind == "OP" and t.value in ")]}":
            depth -= 1
            if depth == 0:
                break
        if depth == 1:
            if t.kind == "OP" and t.value == ",":
                expect = True
            elif expect and t.kind == "IDENT":
                out.add(j)
                expect = False
            elif not (t.kind == "OP" and t.value == opener):
                expect = False
    return out


def scan_resource(text, rel, facts):
    sections = res.parse(text)
    is_project = os.path.basename(rel) == "project.godot"
    for s in sections:
        type_name = s.attr("type")
        if type_name and s.tag in ("ext_resource", "sub_resource", "node", "gd_resource", "gd_scene"):
            _add(facts.names, type_name, Where(rel, s.line))
        script_class = s.attr("script_class")
        if script_class:
            facts.declared.add(script_class)
        for key, toks, line in s.props:
            if is_project:
                facts.settings[f"{s.tag}/{key}" if s.tag else key] = " ".join(t.value for t in toks)
            if type_name == "GDScript" and key == "script/source" and toks and toks[0].kind == "STRING":
                # A built-in script: its source is code, not text.
                scan_gdscript(toks[0].value, rel, facts, line_offset=line - 1)
                continue
            if not is_project:
                facts.props.append((type_name or s.tag, key, " ".join(t.value for t in toks), Where(rel, line)))
            for j, t in enumerate(toks):
                if t.kind == "STRING":
                    facts.strings.append((t.value, Where(rel, t.line)))
                elif t.kind == "IDENT" and j + 2 < len(toks) and t.value == "Object" and toks[j + 1].value == "(":
                    _add(facts.names, toks[j + 2].value, Where(rel, toks[j + 2].line))
