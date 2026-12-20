import os
import re

from . import docs
from .frontend import Definition

PROPERTY_OF = re.compile(r"(\S+)\s+स्य\s+$")


def line_of(text, n):
    """Line n of text, or "" past the end.
    @return (str)"""
    lines = text.split("\n")
    return lines[n] if n < len(lines) else ""


def word_at(fe, line, col):
    """The name or keyword around col in line, with its start and end.
    @return (tuple[int, int, str])"""
    start = col
    while start > 0 and fe.is_name_char(line[start - 1]):
        start -= 1
    end = col
    while end < len(line) and fe.is_name_char(line[end]):
        end += 1
    return start, end, line[start:end]


def owner(line, start):
    """The word before `स्य` that the name at start belongs to, or None.
    @return (str | None)"""
    found = PROPERTY_OF.search(line[:start])
    return found.group(1) if found else None


def keyword_doc(fe, word):
    """The doc of a keyword, following present-tense verb forms to their imperative.
    @return (tuple[str, str] | None)"""
    if word in docs.KEYWORDS:
        return word, docs.KEYWORDS[word][0]
    alias = fe.lexer.VERB_FORM_ALIASES.get(word)
    for canonical, kind in fe.lexer.KEYWORDS.items():
        if alias is not None and kind == alias and canonical in docs.KEYWORDS:
            return canonical, docs.KEYWORDS[canonical][0]
    return None


def module_definitions(fe, text, path, module):
    """The top-level definitions of a module that text imports.
    @return (list)"""
    target = fe.modules(text, path).get(module)
    if not target:
        return []
    with open(target, encoding="utf-8") as f:
        return fe.outline(f.read(), target)


def lookup(fe, text, path, line, start, word):
    """The definition a name refers to: a module's name, a module, or a top-level name here.
    @return (Definition | None)"""
    module = owner(line, start)
    if module is not None:
        return next((d for d in module_definitions(fe, text, path, module) if d.name == word), None)
    target = fe.modules(text, path).get(word)
    if target:
        return Definition(word, "module", 1, target, f'"{word}" आनीयताम् ।')
    return next((d for d in fe.outline(text, path) if d.name == word and d.kind != "test"), None)


def hover(fe, text, path, line_no, col):
    """Markdown describing the word at a position, or None.
    @return (str | None)"""
    line = line_of(text, line_no)
    if line.startswith("#!"):
        name = line[2:].strip()
        return f"**#!{name}**: {docs.PRAGMAS[name]}" if name in docs.PRAGMAS else None
    start, _, word = word_at(fe, line, col)
    if not word:
        return None
    module = owner(line, start)
    if module is not None and module not in fe.modules(text, path) and word in docs.PROPERTIES:
        return f"**स्य {word}**: {docs.PROPERTIES[word]}"
    found = lookup(fe, text, path, line, start, word)
    if found:
        where = "" if found.path == path else f"\n\n{os.path.basename(found.path)}, line {found.line}"
        return f"```sansscript\n{found.signature}\n```\n{found.kind}{where}"
    if word in docs.BUILTINS:
        params, doc = docs.BUILTINS[word]
        return f"```sansscript\n{word}{params}\n```\nbuiltin: {doc}"
    keyword = keyword_doc(fe, word)
    if keyword:
        canonical, doc = keyword
        same = "" if canonical == word else f" (same as {canonical})"
        return f"**{word}**{same}: {doc}"
    return None


def definition(fe, text, path, line_no, col):
    """Where the name at a position is defined, as (path, line), or None.
    @return (tuple[str, int] | None)"""
    line = line_of(text, line_no)
    start, _, word = word_at(fe, line, col)
    found = lookup(fe, text, path, line, start, word) if word else None
    return (found.path, found.line) if found else None


def completions(fe, text, path, line_no, col):
    """Completion items as (label, kind, detail, snippet).
    @return (list[tuple[str, str, str, str]])"""
    line = line_of(text, line_no)[:col]
    start, _, _ = word_at(fe, line, len(line))
    module = owner(line, start)
    if module is not None:
        if module in fe.modules(text, path):
            return [(d.name, d.kind, d.signature, "") for d in module_definitions(fe, text, path, module)]
        return [(name, "property", doc, "") for name, doc in docs.PROPERTIES.items()]
    items = [(name, "keyword", doc, snippet) for name, (doc, snippet) in docs.KEYWORDS.items()]
    items += [(name, "builtin", f"{name}{params}: {doc}", "") for name, (params, doc) in docs.BUILTINS.items()]
    items += [(d.name, d.kind, d.signature, "") for d in fe.outline(text, path) if d.kind != "test"]
    items += [(m, "module", f'"{m}" आनीयताम् ।', "") for m in fe.modules(text, path)]
    return items
