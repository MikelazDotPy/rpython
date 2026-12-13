'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const os = require('node:os');
const { loadDictionary, parseBuiltins } = require('../dictionary');

test('ближайший конфиг, UTF-8 BOM и изменения словаря без выполнения Python', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'rpy-editor-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  const dir = path.join(root, 'мой проект', 'папка');
  await fs.mkdir(dir, { recursive: true });
  await fs.mkdir(path.join(root, 'rpython'));
  await fs.writeFile(path.join(root, 'rpython.json'), '{"keywords":{"if":"когда","else":"иначе"}}');
  const builtinFile = path.join(root, 'rpython', 'builtins_ru.py');
  await fs.writeFile(builtinFile, 'raise RuntimeError("не запускать")\nBUILTINS = {\n  "выведи": print,\n}');
  await fs.writeFile(path.join(root, 'мой проект', 'rpython.json'), '{"keywords":{"else":"нет"}}');
  const config = path.join(dir, 'rpython.json');
  await fs.writeFile(config, '\ufeff{"keywords":{"if":"ежели"}}');
  const first = await loadDictionary(dir);
  assert.equal(first.hard.get('ежели'), 'if');
  assert.equal(first.hard.get('иначе'), 'else');
  assert.equal(first.hard.has('когда'), false);
  assert.equal(first.hard.has('нет'), false);
  assert.deepEqual([...first.builtins], [['выведи', 'print']]);
  await fs.writeFile(config, '{"keywords":{"if":"коли"}}');
  await fs.writeFile(builtinFile, "BUILTINS = {\n    'вводи': input, # комментарий\n}");
  const next = await loadDictionary(dir);
  assert.equal(next.hard.get('коли'), 'if');
  assert.equal(next.hard.has('ежели'), false);
  assert.deepEqual([...next.builtins], [['вводи', 'input']]);
});

test('читаются только алиасы BUILTINS, не другой словарь и не произвольное выражение', () => {
  const text = 'OTHER = {\n    "нет": list,\n}\nBUILTINS = {\n    "да": int,\n    "нет": foo(),\n}';
  assert.deepEqual(parseBuiltins(text), { да: 'int' });
});
