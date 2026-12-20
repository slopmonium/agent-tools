"""Finds GDScript lines that pick engine classes (or methods) at run time, which no scan can see
through. Each one needs a pin (pins.py) saying what it may need, or `keep none`.

Flagged:
  - ClassDB.instantiate / can_instantiate / class_exists / class_call_static
  - load(), ResourceLoader.load / load_threaded_request of a path that isn't under res:// (a path
    starting with a "res://..." string or a const holding one is a project file, which the audit scans)
  - str_to_var, bytes_to_var_with_objects, dict_to_inst, JSON.to_native: data that can create objects
  - Expression: evaluates code at run time
  - call / callv / call_deferred on self, has_method, and Callable(obj, name), with a name that isn't a
    literal. obj.call(x) is not flagged: it can't be told apart from Callable.call(x) without types.
"""
from dataclasses import dataclass

CLASSDB_BY_NAME = {"instantiate", "can_instantiate", "class_exists", "class_call_static"}
LOADERS = {"load", "load_threaded_request"}
DATA_TO_OBJECTS = {"str_to_var", "bytes_to_var_with_objects", "dict_to_inst"}
CALL_BY_NAME = {"call", "callv", "call_deferred"}


@dataclass(frozen=True)
class Site:
    line: int  # line of the call
    statement_line: int  # first line of the statement it is in (a pin above that covers it too)
    what: str
    hint: str = ""  # e.g. the literal class name an instantiate() was given


def find(tokens):
    """Sites in a token list (gdscript_tokenizer.tokenize output, comments and newlines included)."""
    code, starts = _code_with_statement_starts(tokens)
    consts = _res_consts(code)
    out = []
    for i, t in enumerate(code):
        if t.kind != "IDENT":
            continue
        dotted = i > 0 and _is_op(code[i - 1], ".")
        recv = code[i - 2].value if dotted and i > 1 and code[i - 2].kind == "IDENT" else None
        args = _call_args(code, i + 1)
        what, hint = None, ""
        if recv == "ClassDB" and t.value in CLASSDB_BY_NAME:
            what = f"ClassDB.{t.value}()"
            if args and _is_literal(args[0]):
                hint = args[0][0].value
        elif args is not None and ((not dotted and t.value == "load") or (recv == "ResourceLoader" and t.value in LOADERS)):
            if not args or not _is_project_path(args[0], consts):
                what = f"{'ResourceLoader.' if recv else ''}{t.value}() of a path outside res:// or built at run time"
        elif args is not None and not dotted and t.value in DATA_TO_OBJECTS:
            what = f"{t.value}() (the data can create objects)"
        elif recv == "JSON" and t.value == "to_native":
            what = "JSON.to_native() (the data can create objects)"
        elif t.value == "Expression" and not dotted:
            what = "Expression (evaluates code at run time)"
        elif args is not None and t.value in CALL_BY_NAME and (not dotted or recv == "self"):
            if not args or not _is_literal(args[0]):
                what = f"{t.value}() with a method name built at run time"
        elif args is not None and t.value == "has_method":
            if not args or not _is_literal(args[0]):
                what = "has_method() with a name built at run time"
        elif args is not None and t.value == "Callable" and not dotted and len(args) >= 2 and not _is_literal(args[1]):
            what = "Callable(object, name) with a name built at run time"
        if what:
            out.append(Site(t.line, starts[i], what, hint))
    return out


def _is_op(t, value):
    return t.kind == "OP" and t.value == value


def _code_with_statement_starts(tokens):
    """Code tokens (no comments/newlines), and for each the line its statement starts on. A newline
    ends a statement only outside brackets; backslash continuations produce no newline token."""
    code, starts = [], []
    depth, start = 0, None
    for t in tokens:
        if t.kind == "COMMENT":
            continue
        if t.kind == "NEWLINE":
            if depth == 0:
                start = None
            continue
        if start is None:
            start = t.line
        if t.kind == "OP" and t.value in "([{":
            depth += 1
        elif t.kind == "OP" and t.value in ")]}":
            depth = max(0, depth - 1)
        code.append(t)
        starts.append(start)
    return code, starts


def _call_args(code, i):
    """If code[i] opens a call's '(' -> its top-level arguments as token lists, else None."""
    if i >= len(code) or not _is_op(code[i], "("):
        return None
    args, cur, depth = [], [], 0
    for t in code[i + 1:]:
        if t.kind == "OP" and t.value in "([{":
            depth += 1
        elif t.kind == "OP" and t.value in ")]}":
            if depth == 0:
                break
            depth -= 1
        if depth == 0 and _is_op(t, ","):
            args.append(cur)
            cur = []
            continue
        cur.append(t)
    if cur:
        args.append(cur)
    return args


def _is_literal(arg):
    return len(arg) == 1 and arg[0].kind == "STRING"


def _is_project_path(arg, consts):
    first = arg[0] if arg else None
    if first is None:
        return False
    if first.kind == "STRING":
        return first.value.startswith("res://")
    return first.kind == "IDENT" and first.value in consts


def _res_consts(code):
    """Names of consts whose value starts with a "res://..." string: const A = "res://x" / := / : String =."""
    out = set()
    for i, t in enumerate(code):
        if t.kind == "IDENT" and t.value == "const" and i + 1 < len(code) and code[i + 1].kind == "IDENT":
            j = i + 2
            while j < len(code) and not _is_op(code[j], "=") and j < i + 5:
                j += 1
            if j + 1 < len(code) and _is_op(code[j], "=") and code[j + 1].kind == "STRING" \
                    and code[j + 1].value.startswith("res://"):
                out.add(code[i + 1].value)
    return out
