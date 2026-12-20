const vscode = require("vscode");
const { LanguageClient, TransportKind } = require("vscode-languageclient/node");

let client;

/** Start the SansScript language server for .sans files. */
async function activate(context) {
  const config = vscode.workspace.getConfiguration("sansscript");
  const home = config.get("home");
  const serverOptions = {
    command: config.get("server.command"),
    args: home ? ["--sansscript-home", home] : [],
    transport: TransportKind.stdio,
  };
  const clientOptions = {
    documentSelector: [{ scheme: "file", language: "sansscript" }],
  };
  client = new LanguageClient("sansscript", "SansScript", serverOptions, clientOptions);
  try {
    await client.start();
  } catch (e) {
    vscode.window.showErrorMessage(
      `SansScript: cannot start the language server (${e.message}). Install it with \`pip install .\` in the SansScript-LSP repository and set sansscript.home to a SansScript checkout.`
    );
  }
  context.subscriptions.push(
    vscode.workspace.onDidChangeConfiguration((event) => {
      if (!event.affectsConfiguration("sansscript")) return;
      vscode.window
        .showInformationMessage("SansScript: reload the window to use the new settings.", "Reload")
        .then((choice) => choice && vscode.commands.executeCommand("workbench.action.reloadWindow"));
    })
  );
}

/** Stop the language server. */
function deactivate() {
  return client ? client.stop() : undefined;
}

module.exports = { activate, deactivate };
