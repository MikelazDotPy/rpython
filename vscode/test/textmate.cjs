// Optional integration check with VS Code's actual Python TextMate grammar.
// node test/textmate.cjs <MagicPython.tmLanguage.json> [unpacked extension/]
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
async function run(file, root = path.join(__dirname, '..')) {
  const { Registry, INITIAL } = require('vscode-textmate');
  const onig = require('vscode-oniguruma');
  const read = name => JSON.parse(fs.readFileSync(name, 'utf8'));
  const manifest = read(path.join(root, 'package.json'));
  const language = manifest.contributes.languages.find(lang => lang.extensions.includes('.rpy'));
  const config = manifest.contributes.grammars.find(g => g.language === language.id);
  const registry = new Registry({
    onigLib: onig.loadWASM(fs.readFileSync(require.resolve('vscode-oniguruma/release/onig.wasm'))).then(() => onig),
    loadGrammar: async scope => {
      if (scope === config.scopeName) return read(path.join(root, config.path));
      if (scope === 'source.python') return read(file);
      return null;
    },
  });
  const syntax = await registry.loadGrammar(config.scopeName);
  const line = 'числа.добавить(3); math.sqrt(9) + "если" # для';
  const tokens = syntax.tokenizeLine(line, INITIAL).tokens;
  const scope = word => tokens.find(t => t.startIndex <= line.indexOf(word) && t.endIndex > line.indexOf(word)).scopes.at(-1);
  assert.match(scope('добавить'), /function-call/);
  assert.equal(scope('добавить'), scope('sqrt'));
  assert.match(scope('3'), /constant.numeric/);
  assert.match(scope('('), /punctuation/);
  assert.match(scope('+'), /keyword.operator/);
  assert.match(scope('если'), /string/);
  assert.match(scope('для'), /comment/);
  registry.dispose();
  console.log('OK: .rpy → TextMate Python: методы, числа, скобки, оператор, строка и комментарий');
}

if (process.argv[2]) {
  run(...process.argv.slice(2)).catch(error => { console.error(error); process.exitCode = 1; });
} else {
  require('node:test').test.skip('TextMate: укажите путь к MagicPython.tmLanguage.json', () => {});
}
