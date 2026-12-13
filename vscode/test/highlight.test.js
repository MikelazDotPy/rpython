'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const packaged = require('../defaults.json');
// Keep examples stable even when the owner rebuilds the VSIX with a new dictionary.
const defaults = {
  keywords: {
    class: 'класс', def: 'функция', return: 'вернуть', if: 'если', else: 'иначе',
    and: 'и', not: 'не', True: 'Истина', False: 'Ложь', None: 'Ничего', for: 'для', in: 'в',
  },
  soft_keywords: { match: 'совпадение', case: 'случай', type: 'тип', _: '_' },
  builtins: { печатать: 'print', длина: 'len', сумма: 'sum', целое: 'int', диапазон: 'range', строка: 'str' },
};
const { dictionary } = require('../dictionary');
const { highlight } = require('../highlight');

function marked(text, override) {
  return Array.from(highlight(text, dictionary(defaults, override)), t => text.slice(t.start, t.start + t.length));
}

test('базовые слова из комплекта, классы, определения и имена функций', () => {
  const text = 'класс Точка:\n    функция длина(self):\n        вернуть сумма([1]) если Истина и не Ложь иначе Ничего';
  const tokens = [...highlight(text, dictionary(defaults))];
  assert.deepEqual(tokens.map(t => [text.slice(t.start, t.start + t.length), t.type]), [
    ['класс', 'rpyDeclaration'], ['Точка', 'class'], ['функция', 'rpyDeclaration'],
    ['длина', 'function'], ['вернуть', 'rpyControl'], ['сумма', 'function'],
    ['если', 'rpyControl'], ['Истина', 'rpyConstant'], ['и', 'rpyLogical'],
    ['не', 'rpyLogical'], ['Ложь', 'rpyConstant'], ['иначе', 'rpyControl'], ['Ничего', 'rpyConstant'],
  ]);
  assert.equal(tokens[3].modifier, 'declaration');
  assert.equal(tokens[5].modifier, 'defaultLibrary');
  assert.equal(Object.keys(packaged.keywords).length, 35);
  assert.deepEqual(Object.keys(packaged.soft_keywords).sort(), ['_', 'case', 'match', 'type']);
});

test('строки, комментарии, Unicode, длинные имена и атрибуты не перекрашиваются', () => {
  const text = [
    'если_можно = "если печатать(Истина)" # для',
    'ещё_если = r"""вернуть\'',
    'для числа в диапазон"""',
    'числа.добавить(3); math.sqrt(9); obj.если; obj.длина; obj.случай',
    'для2 = 1; если\u0301 = 2',
    'печатать("💡", длина(числа))',
  ].join('\r\n');
  assert.deepEqual(marked(text), ['печатать', 'длина']);
});

test('в f-строках подсвечивается код, но не литералы и не удвоенные скобки', () => {
  const text = [
    'печатать(f"если {{Истина}}: {сумма(x) если Истина иначе 0!r:>{длина(x)}}")',
    "rf'''строка {f\"если {1 если x иначе 'для'}\"}'''",
    'f"{длина({1: \'для\'}) # вернуть',
    '    если x иначе 0}"',
  ].join('\n');
  assert.deepEqual(marked(text), [
    'печатать', 'сумма', 'если', 'Истина', 'иначе', 'длина',
    'если', 'иначе', 'длина', 'если', 'иначе',
  ]);
});

test('match и case только в нужном контексте, маска только в паттерне', () => {
  const code = [
    'тип = совпадение(случай)',
    'тип Контейнер[T] = list[T]',
    'совпадение (x,',
    '            y):',
    '    случай [прочее, *прочее] если прочее: печатать(прочее)',
    '    случай Ф(прочее=прочее):',
    '        случай = 10',
    'случай: int = 0',
  ].join('\n');
  assert.deepEqual(marked(code, { soft_keywords: { _: 'прочее' } }), [
    'тип', 'Контейнер', 'совпадение', 'случай', 'прочее', 'прочее', 'если', 'печатать', 'случай', 'прочее',
  ]);
});

test('локальные имена заменяют старые, не добавляют к ним ещё один цвет', () => {
  const words = { keywords: { if: 'когда', True: 'правда' }, soft_keywords: { type: 'синоним' } };
  assert.deepEqual(marked('когда правда: печатать(если, Истина)\nсиноним Число = целое', words),
    ['когда', 'правда', 'печатать', 'синоним', 'Число', 'целое']);
});

test('тип после точки с запятой и однострочного условия, метод после точки', () => {
  assert.deepEqual(marked('x = 0; тип Имя = int\nесли x: тип Пара[T] = tuple[T, T]\nчисла.добавить(3); числа.удалить(3); math.sqrt(9)'),
    ['тип', 'Имя', 'если', 'тип', 'Пара']);
});
