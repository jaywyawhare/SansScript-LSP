import os
import re
import shutil
import sys
from dataclasses import dataclass


class HomeNotFound(Exception):
    pass


def find_home(explicit=None):
    """The SansScript checkout: the argument, then $SANSSCRIPT_HOME, then the one the `sans` command is in.
    @return (str)"""
    candidates = [explicit, os.environ.get("SANSSCRIPT_HOME")]
    found = shutil.which("sans")
    if found:
        candidates.append(os.path.dirname(os.path.realpath(found)))
    for home in candidates:
        if home and os.path.isfile(os.path.join(home, "bootstrap", "source.py")):
            return os.path.abspath(home)
    raise HomeNotFound(
        "cannot find SansScript: set sansscript.home in the editor, or SANSSCRIPT_HOME, "
        "to a checkout of https://github.com/jaywyawhare/SansScript"
    )


class Frontend:
    def __init__(self, home):
        """Load the lexer, parser and checker of the SansScript checkout at home."""
        self.home = home
        sys.path.insert(0, os.path.join(home, "bootstrap"))
        import ast_nodes
        import lexer
        import parser
        import resolver
        import sans_builtins
        import source

        self.ast = ast_nodes
        self.lexer = lexer
        self.source = source
        self.resolver = resolver
        self.errors = (lexer.LexerError, parser.ParseError, resolver.StaticError, source.SourceError,
                       sans_builtins.SansError, RecursionError)
        self.lib_dir = source.LIB_DIR

    def is_name_char(self, ch):
        """Whether ch can be part of a SansScript name."""
        return self.lexer._is_ident_char(ch) or self.lexer._is_ident_start(ch)

    def check(self, text, path):
        """Parse and check text as the file at path, with its imports read from disk.
        @return (Checked)"""
        try:
            program = self.source.load_program(path, self.lib_dir, text)
            self.resolver.resolve(program)
            return Checked(program=program)
        except self.errors as e:
            return Checked(program=None, problem=self.problem(e))

    def problem(self, e):
        """The message, file and position of a toolchain error.
        @return (Problem)"""
        file = getattr(e, "file", "") or ""
        line = getattr(e, "line", 0) or 0
        token = getattr(e, "token", None)
        col = getattr(e, "col", None) or (token.col if token else None)
        text = getattr(e, "msg", None) or re.sub(r"^(?:.*?: )?line \d+: ", "", str(e))
        return Problem(message=text, file=file, line=line, col=col)

    def outline(self, text, path):
        """Top-level definitions of one file without its imports, from the lines before any parse error.
        @return (list[Definition])"""
        lines = text.split("\n")
        while lines:
            try:
                return self.definitions(self.source.parse_text("\n".join(lines)).stmts, path)
            except self.errors as e:
                bad = getattr(e, "line", 0) or len(lines)
                lines = lines[:min(bad, len(lines)) - 1]
        return []

    def definitions(self, stmts, path):
        """Definitions among top-level statements, skipping the names desugarings add.
        @return (list[Definition])"""
        out = []
        for s in stmts:
            if isinstance(s, self.ast.FuncDef):
                params = ", ".join(p.name + (f"@{p.karaka}" if p.karaka else "") for p in s.params)
                out.append(Definition(s.name, "function", s.line, path, f"क्रिया {s.name} ({params})"))
            elif isinstance(s, self.ast.DeclStmt) and not self.resolver.hidden(s.name):
                kind = "constant" if s.const else "variable"
                out.append(Definition(s.name, kind, s.line, path, f"{'नित्य' if s.const else 'मान'} {s.name}"))
            elif isinstance(s, self.ast.TestBlock):
                out.append(Definition(s.name, "test", s.line, path, f'परीक्षा "{s.name}"'))
        return out

    def modules(self, text, path):
        """The modules text imports, with the file each one names.
        @return (dict[str, str])"""
        out = {}
        for rel in re.findall(r'"([^"\n]+)"\s*(?:आनीयताम्|आनीयते)', text):
            target = self.source.find_import(path, rel, self.lib_dir)
            if target:
                out[self.source.module_alias(rel)] = target
        return out


@dataclass
class Problem:
    message: str
    file: str
    line: int
    col: int | None


@dataclass
class Checked:
    program: object
    problem: Problem | None = None


@dataclass
class Definition:
    name: str
    kind: str
    line: int
    path: str
    signature: str = ""
