"""Reversible edits of other programs' config files (stdlib only).

Used by `CLIToolManager`. The rules every writer here follows:

  1. A file we cannot parse (JSON with comments, broken TOML) is never rewritten: we raise
     `ConfigConflict` and the caller shows the snippet to paste by hand.
  2. Existing settings are kept. A user's value that has to give way is remembered (JSON) or
     commented out with `OFF` (TOML / YAML), so undo can bring it back.
  3. Undo removes only what we added. Anything the user changed after `apply` stays.
  4. `<file>.iishko.bak` is the file as it would be without us, `<file>.iishko.json` records our
     edit. If the file was not touched since `apply`, undo restores the backup byte for byte.
  5. A file is deleted only if it did not exist before us and nothing but our lines is in it.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Callable

try:
    import tomllib
except ImportError:  # Python 3.10
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ImportError:
        tomllib = None  # type: ignore[assignment]

BEGIN = "# >>> iishkoRouter >>>"
END = "# <<< iishkoRouter <<<"
OFF = "# iishko-off: "

_MISSING = object()
_BLOCK_RE = re.compile(rf"^[ \t]*{re.escape(BEGIN)}\n(?:.*\n)*?[ \t]*{re.escape(END)}(?:\n|\Z)", re.M)
_OFF_RE = re.compile(rf"^([ \t]*){re.escape(OFF)}", re.M)
_TOML_TABLE_RE = re.compile(r"^[ \t]*\[{1,2}[^\[\]\n]+\]{1,2}[ \t]*(?:#.*)?$", re.M)

# An editor turns the user's text into the new text plus what undo needs to know.
Editor = Callable[[str], tuple[str, dict[str, Any]]]
# A finder recognises our lines in a file with no record next to it, e.g. one written by router <= 4.1.
# (text, backup_text) -> None if there is nothing of ours, else
#   {"mode": "merged", "text": <the file without our lines>}
#   {"mode": "replaced", "text": <lines added since>}   4.1 overwrote the whole file, `.bak` has the original
Finder = Callable[[str, str], "dict[str, str] | None"]


class ConfigConflict(Exception):
    """The file cannot be edited safely. Nothing has been written."""


# --- File I/O -----------------------------------------------------------------

def backup_path(target: Path) -> Path:
    return Path(f"{target}.iishko.bak")


def state_path(target: Path) -> Path:
    return Path(f"{target}.iishko.json")


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError as exc:
        raise ConfigConflict("файл не в UTF-8") from exc


def _encode(text: str, like: bytes) -> bytes:
    return (text.replace("\n", "\r\n") if b"\r\n" in like else text).encode("utf-8")


def write_atomic(target: Path, raw: bytes) -> None:
    """Replace the file in one step, keeping its mode and following symlinked dotfiles."""
    real = target.resolve() if target.is_symlink() else target
    real.parent.mkdir(parents=True, exist_ok=True)
    old = real.stat() if real.exists() else None
    mode = old.st_mode & 0o777 if old else 0o600
    tmp = real.with_name(f"{real.name}.iishko.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw)
        os.chmod(tmp, mode)
        if old:
            with contextlib.suppress(OSError, AttributeError):  # no os.chown on Windows
                os.chown(tmp, old.st_uid, old.st_gid)
        os.replace(tmp, real)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def load_state(target: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(state_path(target).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and {"sha", "existed", "edit"} <= data.keys() else None


# --- JSON ---------------------------------------------------------------------

def parse_json_object(text: str) -> dict[str, Any]:
    if not text.strip():
        return {}
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ConfigConflict("это не чистый JSON (комментарии или лишняя запятая)") from exc
    if not isinstance(data, dict):
        raise ConfigConflict("в корне файла не объект JSON")
    return data


def _get(data: Any, path: list[str]) -> Any:
    for key in path:
        if not isinstance(data, dict) or key not in data:
            return _MISSING
        data = data[key]
    return data


def get_path(data: dict[str, Any], path: tuple[str, ...]) -> Any:
    """Value at `path`, or None."""
    val = _get(data, list(path))
    return None if val is _MISSING else val


def _dump_like(data: dict[str, Any], like: str) -> str:
    m = re.search(r"^([ \t]+)\"", like, re.M)
    tail = "\n" if like.endswith("\n") or not like.strip() else ""
    return json.dumps(data, indent=m.group(1) if m else 2, ensure_ascii=False) + tail


def json_edit(values: dict[tuple[str, ...], Any]) -> Editor:
    """Editor that sets each path, remembering what was there before."""

    def _edit(text: str) -> tuple[str, dict[str, Any]]:
        data = parse_json_object(text)
        ops: list[dict[str, Any]] = []
        for path, value in values.items():
            made = []
            node = data
            for i, key in enumerate(path[:-1]):
                if key not in node:
                    node[key] = {}
                    made.append(list(path[: i + 1]))
                elif not isinstance(node[key], dict):
                    raise ConfigConflict(f"поле {'.'.join(path[: i + 1])} не объект")
                node = node[key]
            old = node.get(path[-1], _MISSING)
            node[path[-1]] = value
            op: dict[str, Any] = {"path": list(path), "new": value}
            if old is not _MISSING:
                op["old"] = old
            if made:
                op["made"] = made
            ops.append(op)
        return _dump_like(data, text), {"json": ops}

    return _edit


def _json_undo(text: str, ops: list[dict[str, Any]]) -> tuple[str, list[str]]:
    data = parse_json_object(text)
    kept: list[str] = []
    for op in reversed(ops):
        path, new = op["path"], op["new"]
        parent = _get(data, path[:-1]) if len(path) > 1 else data
        cur = _get(data, path)
        if not isinstance(parent, dict) or cur is _MISSING:
            continue
        if cur != new and path[-1] != "iishkorouter":  # an entry under our own name is ours whatever is inside
            kept.append(".".join(path))
            continue
        old = op.get("old", _MISSING)
        if old is _MISSING:
            del parent[path[-1]]
        else:
            parent[path[-1]] = old
    for op in ops:
        for path in reversed(op.get("made") or []):
            if _get(data, path) == {}:
                parent = _get(data, path[:-1]) if len(path) > 1 else data
                del parent[path[-1]]
    return _dump_like(data, text), kept


def json_finder(owned: dict[tuple[str, ...], Callable[[Any], bool]], overwrote: bool = False) -> Finder:
    """`owned` maps every path 4.1 wrote to a check that the value is still ours.

    The first path decides whether the file is ours at all. `overwrote`: 4.1 replaced the whole
    file instead of merging into it.
    """

    def _find(text: str, backup: str) -> dict[str, str] | None:
        try:
            data = parse_json_object(text)
        except ConfigConflict:
            return None
        mine = [p for p, check in owned.items() if (v := _get(data, list(p))) is not _MISSING and check(v)]
        if not mine or mine[0] != next(iter(owned)):
            return None
        before, mode = {}, "replaced"
        if not overwrote:
            try:
                before, mode = parse_json_object(backup), "merged"
            except ConfigConflict:
                pass  # 4.1 replaced a file with comments by its own JSON
        ops = []
        for path in mine:
            op: dict[str, Any] = {"path": list(path), "new": _get(data, list(path))}
            if (old := _get(before, list(path))) is not _MISSING:
                op["old"] = old
            op["made"] = [list(path[:i]) for i in range(1, len(path)) if _get(before, list(path[:i])) is _MISSING]
            ops.append(op)
        return {"mode": mode, "text": _json_undo(text, ops)[0]}

    return _find


def text_finder(pattern: str, overwrote: bool = True) -> Finder:
    """Our marked block, or the fixed template 4.1 wrote."""
    rx = re.compile(pattern, re.M)

    def _find(text: str, _backup: str) -> dict[str, str] | None:
        if BEGIN in text:
            return {"mode": "merged", "text": strip_managed(text)}
        rest, n = rx.subn("", text)
        return {"mode": "replaced" if overwrote else "merged", "text": rest} if n else None

    return _find


# --- Text formats with `#` comments (shell, TOML, YAML) -------------------------

def strip_managed(text: str) -> str:
    """Exact inverse of the text editors below: drop our blocks, switch the user's lines back on."""
    out = _BLOCK_RE.sub("", text)
    if BEGIN in out or END in out:
        raise ConfigConflict("метки iishkoRouter в файле повреждены")
    return _OFF_RE.sub(r"\1", out)


def _block(body: str, indent: str = "") -> str:
    return "".join(f"{indent}{ln}\n" for ln in (BEGIN, *body.strip("\n").split("\n"), END))


def _append(text: str, block: str) -> str:
    return text + ("\n" if text and not text.endswith("\n") else "") + block


def block_edit(body: str) -> Editor:
    """Append one managed block (shell rc files, .env)."""
    return lambda text: (_append(text, _block(body)), {})


def _switch_off(text: str, keys: list[str], sep: str) -> str:
    """Comment out `key<sep>...` lines (for YAML: top level only, with the value's indented lines)."""
    lead = r"[ \t]*" if sep == "=" else ""
    head = re.compile(rf"^{lead}[\"']?(?:{'|'.join(map(re.escape, keys))})[\"']?[ \t]*{sep}")
    out: list[str] = []
    cont = False
    for ln in text.splitlines(keepends=True):
        if head.match(ln):
            cont = sep == ":"
        elif not (cont and ln.strip() and ln[0] in " \t"):
            cont = False
            out.append(ln)
            continue
        out.append(OFF + ln)
    return "".join(out)


def _check_toml(text: str, what: str) -> None:
    if tomllib is None:
        raise ConfigConflict("чтобы править TOML на Python 3.10, поставь пакет: pip install tomli")
    try:
        tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigConflict(f"{what}: {exc}") from exc


def toml_edit(top: dict[str, str], table: str, body: str) -> Editor:
    """Set top-level keys and add one table, leaving the rest of the TOML file alone.

    Values are passed as ready TOML literals. If `table` already exists, its conflicting keys are
    commented out and ours go right under its header.
    """
    keys = [ln.split("=", 1)[0].strip() for ln in body.strip("\n").split("\n")]

    def _edit(text: str) -> tuple[str, dict[str, Any]]:
        if text.strip():
            _check_toml(text, "не разобрать TOML")
        first = _TOML_TABLE_RE.search(text)
        cut = first.start() if first else len(text)
        head, rest = text[:cut], text[cut:]
        if top:
            head = _block("\n".join(f"{k} = {v}" for k, v in top.items())) + _switch_off(head, list(top), "=")
        m = re.search(rf"^[ \t]*\[{re.escape(table)}\][ \t]*(?:#.*)?\n?", rest, re.M)
        if m:
            nxt = _TOML_TABLE_RE.search(rest, m.end())
            end = nxt.start() if nxt else len(rest)
            section = _switch_off(rest[m.end() : end], keys, "=")
            out = head + _append(rest[: m.end()], _block(body)) + section + rest[end:]
        else:
            out = _append(head + rest, _block(f"[{table}]\n{body}"))
        if text.strip():
            _check_toml(out, "правка сломала бы TOML")
        return out, {}

    return _edit


def yaml_edit(values: dict[str, str]) -> Editor:
    """Set plain top-level `key: value` pairs in a YAML mapping."""

    def _edit(text: str) -> tuple[str, dict[str, Any]]:
        _check_block_yaml(text)
        body = "\n".join(f"{k}: {v}" for k, v in values.items())
        return _append(_switch_off(text, list(values), ":"), _block(body)), {"flat": dict(values)}

    return _edit


def _check_block_yaml(text: str) -> None:
    body = [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if body and body[0].lstrip()[0] in "{[":
        raise ConfigConflict("YAML записан в одну строку ({...})")
    if any(ln.rstrip() == "..." for ln in body) or sum(ln.startswith("---") for ln in body) > 1:
        raise ConfigConflict("в YAML несколько документов")


def yaml_list_item_edit(key: str, item: str, header: str) -> Editor:
    """Insert one item at the top of a block list under top-level `key`.

    `item` is written with two-space list indentation; `header` is used only for an empty file.
    """

    def _edit(text: str) -> tuple[str, dict[str, Any]]:
        _check_block_yaml(text)
        m = re.search(rf"^{re.escape(key)}:[ \t]*(.*)$", text, re.M)
        if not m:
            lead = header.strip("\n") + "\n" if not text.strip() else ""
            return _append(text, _block(f"{lead}{key}:\n{item}")), {}
        value = m.group(1).split("#", 1)[0].strip()
        if value in ("[]", "null", "~"):
            off = text[: m.start()] + OFF + text[m.start() :]
            return _append(off, _block(f"{key}:\n{item}")), {}
        if value:
            raise ConfigConflict(f"список {key} записан в одну строку")
        at = text.find("\n", m.end()) + 1 or len(text)
        first = re.match(r"(?:[ \t]*(?:#.*)?\n)*([ \t]*)-\s", text[at:])
        pad = first.group(1) if first else "  "
        body = "\n".join(pad + ln[2:] for ln in item.strip("\n").split("\n"))
        return _append(text[:at], _block(body)) + text[at:], {}

    return _edit


def _yaml_flat_undo(text: str, flat: dict[str, str], original: str) -> str:
    """For programs that rewrite their YAML and drop comments (Goose): undo by value."""
    for key, value in flat.items():
        line = re.compile(rf"^{re.escape(key)}:[ \t]*[\"']?{re.escape(value)}[\"']?[ \t]*\n?", re.M)
        before = re.search(rf"^{re.escape(key)}:.*\n?", original, re.M)
        text = line.sub(lambda _m, b=before: b.group(0) if b else "", text, count=1)
    return text


# --- Apply / undo -------------------------------------------------------------

def _read(path: Path) -> bytes:
    return path.read_bytes() if path.is_file() else b""


def _blank(raw: bytes) -> bool:
    return raw.strip() in (b"", b"{}")


def _spare(target: Path) -> Path:
    n = 1
    while (path := Path(f"{target}.iishko.old{n}")).exists():
        n += 1
    return path


def _without_ours(target: Path, state: dict[str, Any] | None, find: Finder) -> tuple[bytes, list[str], bool] | None:
    """The file as it would be without us, or None if there is nothing of ours in it.

    Returns (content, our keys the user has changed since, whether `.bak` holds lines this content lacks).
    """
    raw, bak = _read(target), backup_path(target)
    text, saved = _decode(raw), _read(bak)
    if state:
        if _sha(raw) == state["sha"] and (bak.is_file() or not state["existed"]):
            return saved, [], False
        edit, kept = state["edit"], []
        if "json" in edit:
            clean, kept = _json_undo(text, edit["json"])
        else:
            clean = strip_managed(text)
            if "flat" in edit and BEGIN not in text:
                clean = _yaml_flat_undo(clean, edit["flat"], _decode(saved))
        return _encode(clean, raw), kept, False
    found = find(text, _decode(saved))
    if found is None:
        return None
    rest, replaced = _encode(found["text"], raw), found["mode"] == "replaced"
    return (saved, [], False) if replaced and _blank(rest) else (rest, [], replaced)


def apply_edit(target: Path, edit: Editor, find: Finder) -> dict[str, Any]:
    """Apply `edit` on top of the user's own version of the file. Safe to repeat."""
    bak, existed = backup_path(target), target.is_file()
    state = load_state(target) if existed else None
    ours = _without_ours(target, state, find) if existed else None
    if ours:
        base, _, spare_bak = ours
        existed = bak.is_file() or bool(state and state["existed"]) or not _blank(base)
    else:
        base, spare_bak = _read(target), True  # a leftover .bak of unknown age
    out: dict[str, Any] = {}

    new_text, edit_state = edit(_decode(base))
    new = _encode(new_text, base or _read(target))
    if spare_bak and bak.is_file() and _read(bak) != base:
        out["old_backup"] = str(_spare(target))
        os.replace(bak, out["old_backup"])
    if existed:
        write_atomic(bak, base)
        os.chmod(bak, target.stat().st_mode & 0o777)
        out["backup"] = str(bak)
    else:
        bak.unlink(missing_ok=True)
    record = {"sha": _sha(new), "existed": existed, "edit": edit_state}
    write_atomic(state_path(target), json.dumps(record, ensure_ascii=False).encode("utf-8"))
    write_atomic(target, new)
    return out


def undo_edit(target: Path, find: Finder) -> dict[str, Any]:
    """Take our edit out of the file. The user's own changes made since `apply` stay."""
    bak, state = backup_path(target), load_state(target)
    existed = bak.is_file() or bool(state and state["existed"])
    out: dict[str, Any] = {"ok": True}

    if target.is_file():
        ours = _without_ours(target, state, find)
        if ours is None:
            return {"ok": False, "error": "откатывать нечего: записей iishkoRouter в файле нет, он не тронут"}
        result, kept, original_in_bak = ours
        if kept:
            out["kept"] = kept
        if original_in_bak and bak.is_file():
            out["edited_copy"] = str(_spare(target))
            write_atomic(Path(out["edited_copy"]), _read(target))
            result = _read(bak)
    elif state and bak.is_file():
        result = _read(bak)
    else:
        state_path(target).unlink(missing_ok=True)
        return {"ok": False, "error": "откатывать нечего: файла нет"}

    if existed or not _blank(result):
        write_atomic(target, result)
        out["restored"] = str(target)
    else:
        target.unlink()
        out["removed"] = str(target)
    bak.unlink(missing_ok=True)
    state_path(target).unlink(missing_ok=True)
    return out
