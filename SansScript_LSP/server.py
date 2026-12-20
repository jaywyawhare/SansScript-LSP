import os
import re
from urllib.parse import unquote, urlparse

from lsprotocol import types as lsp
from pygls.lsp.server import LanguageServer

from . import __version__, features

KINDS = {
    "function": (lsp.SymbolKind.Function, lsp.CompletionItemKind.Function),
    "variable": (lsp.SymbolKind.Variable, lsp.CompletionItemKind.Variable),
    "constant": (lsp.SymbolKind.Constant, lsp.CompletionItemKind.Constant),
    "test": (lsp.SymbolKind.Event, lsp.CompletionItemKind.Event),
    "module": (lsp.SymbolKind.Module, lsp.CompletionItemKind.Module),
    "keyword": (lsp.SymbolKind.Key, lsp.CompletionItemKind.Keyword),
    "builtin": (lsp.SymbolKind.Function, lsp.CompletionItemKind.Function),
    "property": (lsp.SymbolKind.Property, lsp.CompletionItemKind.Property),
}


def path_of(uri):
    """The file system path of a file: URI.
    @return (str)"""
    return unquote(urlparse(uri).path)


def uri_of(path):
    """The file: URI of a path.
    @return (str)"""
    return "file://" + os.path.abspath(path)


def diagnostics(fe, text, path):
    """The toolchain's first error for text, as LSP diagnostics.
    @return (list[lsp.Diagnostic])"""
    problem = fe.check(text, path).problem
    if problem is None:
        return []
    lines = text.split("\n")
    if problem.file:
        index = next((i for i, ln in enumerate(lines) if f'"{problem.file}"' in ln), 0)
        message = f"{problem.file}, line {problem.line}: {problem.message}"
        start, end = 0, len(lines[index])
    else:
        index = min(max(problem.line - 1, 0), len(lines) - 1)
        message = problem.message
        text_line = lines[index]
        if problem.col:
            start = min(problem.col - 1, len(text_line))
            end = features.word_at(fe, text_line, start)[1] if start < len(text_line) else start
            end = max(end, start + 1)
        else:
            named = re.search(r"'([^']+)'", message)
            column = text_line.find(named.group(1)) if named else -1
            if column >= 0:
                start, end = column, column + len(named.group(1))
            else:
                start, end = len(text_line) - len(text_line.lstrip()), len(text_line)
    rng = lsp.Range(lsp.Position(index, start), lsp.Position(index, end))
    return [lsp.Diagnostic(range=rng, message=message, severity=lsp.DiagnosticSeverity.Error, source="sansscript")]


def create_server(fe):
    """A language server answering from the SansScript frontend fe.
    @return (LanguageServer)"""
    server = LanguageServer("SansScript-LSP", __version__)

    def document(uri):
        doc = server.workspace.get_text_document(uri)
        return doc.source, path_of(uri)

    def publish(uri):
        text, path = document(uri)
        server.text_document_publish_diagnostics(
            lsp.PublishDiagnosticsParams(uri=uri, diagnostics=diagnostics(fe, text, path))
        )

    @server.feature(lsp.TEXT_DOCUMENT_DID_OPEN)
    def did_open(params: lsp.DidOpenTextDocumentParams):
        publish(params.text_document.uri)

    @server.feature(lsp.TEXT_DOCUMENT_DID_CHANGE)
    def did_change(params: lsp.DidChangeTextDocumentParams):
        publish(params.text_document.uri)

    @server.feature(lsp.TEXT_DOCUMENT_DID_SAVE)
    def did_save(params: lsp.DidSaveTextDocumentParams):
        publish(params.text_document.uri)

    @server.feature(lsp.TEXT_DOCUMENT_DID_CLOSE)
    def did_close(params: lsp.DidCloseTextDocumentParams):
        server.text_document_publish_diagnostics(
            lsp.PublishDiagnosticsParams(uri=params.text_document.uri, diagnostics=[])
        )

    @server.feature(lsp.TEXT_DOCUMENT_HOVER)
    def hover(params: lsp.HoverParams):
        text, path = document(params.text_document.uri)
        value = features.hover(fe, text, path, params.position.line, params.position.character)
        if value is None:
            return None
        return lsp.Hover(contents=lsp.MarkupContent(kind=lsp.MarkupKind.Markdown, value=value))

    @server.feature(lsp.TEXT_DOCUMENT_DEFINITION)
    def definition(params: lsp.DefinitionParams):
        text, path = document(params.text_document.uri)
        found = features.definition(fe, text, path, params.position.line, params.position.character)
        if found is None:
            return None
        target, line = found
        position = lsp.Position(max(line - 1, 0), 0)
        return lsp.Location(uri=uri_of(target), range=lsp.Range(position, position))

    @server.feature(lsp.TEXT_DOCUMENT_COMPLETION, lsp.CompletionOptions(trigger_characters=[" "]))
    def completion(params: lsp.CompletionParams):
        text, path = document(params.text_document.uri)
        items = []
        for label, kind, detail, snippet in features.completions(
            fe, text, path, params.position.line, params.position.character
        ):
            items.append(lsp.CompletionItem(
                label=label,
                kind=KINDS[kind][1],
                detail=detail,
                insert_text=snippet or None,
                insert_text_format=lsp.InsertTextFormat.Snippet if snippet else None,
            ))
        return lsp.CompletionList(is_incomplete=False, items=items)

    @server.feature(lsp.TEXT_DOCUMENT_DOCUMENT_SYMBOL)
    def document_symbol(params: lsp.DocumentSymbolParams):
        text, path = document(params.text_document.uri)
        lines = text.split("\n")
        symbols = []
        for d in fe.outline(text, path):
            row = max(d.line - 1, 0)
            whole = lsp.Range(lsp.Position(row, 0), lsp.Position(row, len(lines[row]) if row < len(lines) else 0))
            symbols.append(lsp.DocumentSymbol(
                name=d.name, detail=d.signature, kind=KINDS[d.kind][0], range=whole, selection_range=whole,
            ))
        return symbols

    return server
