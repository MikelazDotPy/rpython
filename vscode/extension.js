'use strict';

const path = require('node:path');
const vscode = require('vscode');
const { loadDictionary } = require('./dictionary');
const { highlight, tokenTypes, modifiers } = require('./highlight');

function activate(context) {
  const legend = new vscode.SemanticTokensLegend(tokenTypes, modifiers);
  const changes = new vscode.EventEmitter();
  const dictionaries = new Map();
  function refresh() {
    dictionaries.clear();
    changes.fire();
  }
  context.subscriptions.push(changes);
  for (const pattern of ['**/rpython.json', '**/rpython/builtins_ru.py']) {
    const watcher = vscode.workspace.createFileSystemWatcher(pattern);
    context.subscriptions.push(watcher, watcher.onDidChange(refresh),
      watcher.onDidCreate(refresh), watcher.onDidDelete(refresh));
  }
  // Also works when opening a single script and its dictionary without a workspace.
  context.subscriptions.push(vscode.workspace.onDidSaveTextDocument(doc => {
    if (/(?:^|\/)(?:rpython\.json|rpython\/builtins_ru\.py)$/.test(doc.uri.path)) refresh();
  }));

  const provider = {
    onDidChangeSemanticTokens: changes.event,
    async provideDocumentSemanticTokens(document, cancel) {
      const dir = document.uri.scheme === 'file' ? path.dirname(document.uri.fsPath) : null;
      if (!dictionaries.has(dir)) dictionaries.set(dir, loadDictionary(dir));
      const words = await dictionaries.get(dir);
      if (cancel.isCancellationRequested) return;
      const builder = new vscode.SemanticTokensBuilder(legend);
      for (const { start, length, type, modifier } of highlight(document.getText(), words)) {
        const { line, character } = document.positionAt(start);
        const mask = modifier ? 1 << modifiers.indexOf(modifier) : 0;
        builder.push(line, character, length, tokenTypes.indexOf(type), mask);
      }
      return builder.build();
    },
  };
  context.subscriptions.push(vscode.languages.registerDocumentSemanticTokensProvider(
    'rpython', provider, legend
  ));
}

module.exports = { activate };
