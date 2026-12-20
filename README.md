# SansScript LSP

A language server and VS Code extension for [SansScript](https://github.com/jaywyawhare/SansScript),
the programming language written in Devanagari with Sanskrit grammar.

The server does not parse SansScript itself. It loads the lexer, parser and
checker of a SansScript checkout, so every error you see in the editor is the
error `./sans` would print, word for word, and the server never falls behind
the language.

| Feature | What you get |
|---------|--------------|
| Diagnostics | The toolchain's first error as you type: syntax, unknown names with a "did you mean", constants, imports, module names, wrong builtin arity |
| Hover | Keywords in English (present-tense verb forms too), builtins and properties, your functions and names, and functions of imported modules with their file and line |
| Completion | Keywords with block snippets, builtins, your top-level names, imported modules; after `सूची स्य `, that module's functions; after `x स्य `, properties |
| Go to definition | Your functions and names, imported modules, and a module's functions (`सूची स्य योगः` opens `lib/सूची.sans`) |
| Outline | Top-level functions, names, constants and `परीक्षा` tests |

## Install

You need Python 3.10 or newer and a checkout of SansScript.

```bash
git clone https://github.com/jaywyawhare/SansScript
git clone https://github.com/jaywyawhare/SansScript-LSP
cd SansScript-LSP && pip install .
```

This installs the `SansScript-LSP` command. It finds SansScript from
`--sansscript-home`, then `$SANSSCRIPT_HOME`, then the checkout the `sans`
command on your `PATH` belongs to.

### VS Code

```bash
cd vscode-extension
npm install
npx @vscode/vsce package
code --install-extension sansscript-lsp-0.2.0.vsix
```

Set `sansscript.home` to your SansScript checkout if the server cannot find it.
The extension also highlights `.sans` files and gives them the SansScript icon.
Use it instead of the highlighting-only extension in `SansScript/editors/vscode`.

### Neovim

```lua
vim.filetype.add({ extension = { sans = "sansscript" } })

vim.api.nvim_create_autocmd("FileType", {
  pattern = "sansscript",
  callback = function()
    vim.lsp.start({
      name = "SansScript-LSP",
      cmd = { "SansScript-LSP", "--sansscript-home", vim.fn.expand("~/SansScript") },
    })
  end,
})
```

### Emacs (eglot)

```elisp
(define-derived-mode sansscript-mode prog-mode "SansScript")
(add-to-list 'auto-mode-alist '("\\.sans\\'" . sansscript-mode))
(add-to-list 'eglot-server-programs '(sansscript-mode . ("SansScript-LSP")))
```

## Development

```bash
SANSSCRIPT_HOME=../SansScript python -m unittest discover -s tests -t .
./scripts/sync-from-sansscript.sh ../SansScript
```

The tests run every feature against a real SansScript checkout, and fail when a
keyword, builtin or pragma of the language has no documentation in
`SansScript_LSP/docs.py`. The sync script copies the grammar, the language
configuration and the icons from `SansScript/editors/vscode`, so highlighting
has one source.

| Path | What |
|------|------|
| `SansScript_LSP/frontend.py` | Finds the SansScript checkout and checks code with it |
| `SansScript_LSP/features.py` | Hover, completion, go to definition |
| `SansScript_LSP/docs.py` | English documentation of keywords, builtins, properties and pragmas |
| `SansScript_LSP/server.py` | The LSP wiring (pygls) |
| `vscode-extension/` | The VS Code client, grammar and icons |
