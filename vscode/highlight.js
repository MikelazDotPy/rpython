'use strict';

// The editor and JS both count UTF-16 code units. Keep offsets in the original
// text (including CRLF, emoji and combining marks); don't translate the source.
const tokenTypes = ['rpyControl', 'rpyConstant', 'rpyDeclaration', 'rpyLogical', 'function', 'class'];
const modifiers = ['declaration', 'defaultLibrary'];
const identifier = /[_\p{ID_Start}][_\p{ID_Continue}]*/uy;
const quote = /([rubft]|br|rb|fr|rf|tr|rt)?("""|'''|"|')/iy;
const number = /(?:0[xX][\da-fA-F_]+|0[bBoO][\d_]+|(?:\d[\d_]*\.?[\d_]*|\.\d[\d_]*)(?:[eE][+-]?[\d_]+)?[jJ]?)/y;

// Only words in Python code can carry an extra colour. TextMate handles the
// rest. A stack distinguishes strings, replacement fields and format specs.
function* statements(text) {
  const stack = [{ kind: 'code', depth: 0 }];
  let tokens = [];
  let indent = 0;
  let i = 0;
  while (i < text.length) {
    const mode = stack[stack.length - 1];
    const c = text[i];
    if (mode.kind !== 'code') {
      if (mode.end && text.startsWith(mode.end, i)) {
        stack.pop();
        i += mode.end.length;
      } else if (mode.end && c === '\\') {
        if (!mode.raw && text.startsWith('\\N{', i)) {
          const closing = text.indexOf('}', i + 3);
          if (closing !== -1) { i = closing + 1; continue; }
        }
        // A backslash does not escape an f-string's opening brace.
        i += text[i + 1] === '{' ? 1 : text[i + 1] === '\r' ? 3 : 2;
      } else if (mode.end?.length === 1 && (c === '\n' || c === '\r')) {
        stack.pop(); // recover after an unfinished single-line string
      } else if (mode.formatted && c === '{') {
        if (mode.end && text[i + 1] === '{') i += 2;
        else { stack.push({ kind: 'code', depth: 0, field: true }); i++; }
      } else {
        if (mode.kind === 'format' && c === '}') stack.pop();
        i++;
      }
      continue;
    }

    if (mode.field && !mode.depth) {
      if (c === '}') { stack.pop(); i++; continue; }
      if (c === ':') { stack.pop(); stack.push({ kind: 'format', formatted: true }); i++; continue; }
      if (c === '!' && /[ars]/.test(text[i + 1])) { i += 2; continue; }
    }
    if (c === '#') {
      while (i < text.length && !/[\n\r]/.test(text[i])) i++;
      continue;
    }
    if (c === '\\' && /[\r\n]/.test(text[i + 1])) {
      i += text[i + 1] === '\r' ? 3 : 2;
      continue;
    }
    if (c === '\n' || c === '\r') {
      if (!mode.depth && !mode.field) {
        if (tokens.length) yield { tokens, indent };
        tokens = [];
        indent = 0;
      }
      i++;
      continue;
    }
    if (/\s/.test(c)) {
      if (!tokens.length) indent += c === '\t' ? 8 - indent % 8 : 1;
      i++;
      continue;
    }

    const start = i;
    const depth = mode.depth + (mode.field ? 1 : 0);
    quote.lastIndex = identifier.lastIndex = number.lastIndex = i;
    const literal = quote.exec(text);
    if (literal) {
      const prefix = literal[1] || '';
      stack.push({ kind: 'string', end: literal[2], formatted: /[ft]/i.test(prefix), raw: /r/i.test(prefix) });
      i = quote.lastIndex;
      tokens.push({ value: 'string literal', start, depth });
    } else if (identifier.test(text)) {
      i = identifier.lastIndex;
      tokens.push({ value: text.slice(start, i), word: true, start, depth });
    } else if (number.test(text)) {
      i = number.lastIndex;
      tokens.push({ value: 'number literal', start, depth });
    } else {
      if ('([{'.includes(c)) mode.depth++;
      if (')]}'.includes(c)) mode.depth = Math.max(0, mode.depth - 1);
      const value = (c === ':' || c === '=') && text[i + 1] === '=' ? c + '=' : c;
      tokens.push({ value, start, depth });
      i += value.length;
    }
  }
  if (tokens.length) yield { tokens, indent };
}

function keywordType(word) {
  if (['False', 'None', 'True'].includes(word)) return 'rpyConstant';
  if (['and', 'or', 'not', 'in', 'is'].includes(word)) return 'rpyLogical';
  if (['def', 'class', 'lambda', 'async', 'type'].includes(word)) return 'rpyDeclaration';
  return 'rpyControl';
}

function* highlight(text, { hard, soft, builtins }) {
  const matches = [];
  const is = (token, word) => token?.value === word || soft.get(token?.value) === word;
  for (const { tokens, indent } of statements(text)) {
    while (matches.length && matches.at(-1).indent >= indent) matches.pop();
    const parent = matches.at(-1);
    if (parent) parent.child ??= indent;

    // Contextual words remain ordinary identifiers outside a matching header.
    let header, patternEnd = 0;
    const colon = tokens.findIndex(t => !t.depth && t.value === ':');
    if (colon > 1 && colon === tokens.length - 1 && is(tokens[0], 'match')) {
      header = 'match';
      matches.push({ indent });
    } else if (colon > 1 && parent?.child === indent && is(tokens[0], 'case')) {
      header = 'case';
      patternEnd = colon;
    }

    let aliasName = -1;
    for (let j = 0; j < tokens.length; j++) {
      const { word, value, start, depth } = tokens[j];
      if (!word || tokens[j - 1]?.value === '.') continue;
      const prev = tokens[j - 1]?.value;
      const next = tokens[j + 1]?.value;
      const before = tokens[j - 2]?.value === '.' ? null : hard.get(prev) || prev;
      let keyword = hard.get(value);
      if (j === 0 && header) keyword = header;
      if (!depth && is(tokens[j], 'type') && (j === 0 || prev === ';' || prev === ':') &&
          tokens[j + 1]?.word && ['=', '['].includes(tokens[j + 2]?.value)) {
        keyword = 'type';
        aliasName = j + 1;
      }
      if (!depth && (keyword === 'if' || value === 'if')) patternEnd = 0;
      if (j < patternEnd && is(tokens[j], '_') && !['=', '.', '('].includes(next)) keyword = '_';

      let type, modifier;
      if (before === 'def' || before === 'class' || j === aliasName) {
        type = before === 'def' ? 'function' : 'class';
        modifier = 'declaration';
      } else if (keyword) {
        type = keywordType(keyword);
      } else if (builtins.has(value)) {
        type = /^[A-Z]/.test(builtins.get(value)) ? 'class' : 'function';
        modifier = 'defaultLibrary';
      }
      if (type) yield { start, length: value.length, type, modifier };
    }
  }
}

module.exports = { tokenTypes, modifiers, highlight };
