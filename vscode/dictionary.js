'use strict';

const fs = require('node:fs/promises');
const path = require('node:path');

// Read only the flat string → name entries of BUILTINS, never import or eval user code.
function parseBuiltins(source) {
  const block = source.match(/^BUILTINS\s*=\s*\{([^}]*)\}/mu);
  const entry = /^\s*(['"])([_\p{ID_Start}][_\p{ID_Continue}]*)\1\s*:\s*([A-Za-z_]\w*)\s*,?\s*(?:#.*)?$/gmu;
  return Object.fromEntries(Array.from((block?.[1] ?? '').matchAll(entry), m => [m[2], m[3]]));
}

async function readFile(file) {
  try {
    const stat = await fs.lstat(file);
    if (!stat.isFile() || stat.size > 1_048_576) return;
    return (await fs.readFile(file, 'utf8')).replace(/^\uFEFF/, '');
  } catch {
    // Missing or inaccessible. The extension also works outside a project.
  }
}

function lookup(base, local = {}) {
  const result = new Map();
  for (const [name, fallback] of Object.entries(base)) {
    const word = local?.[name];
    result.set(typeof word === 'string' ? word : fallback, name);
  }
  return result;
}

function dictionary(base, local) {
  return {
    hard: lookup(base.keywords, local?.keywords),
    soft: lookup(base.soft_keywords, local?.soft_keywords),
    builtins: new Map(Object.entries(base.builtins)),
  };
}

async function loadDictionary(directory) {
  const defaults = require('./defaults.json');
  let nearest;
  // A nested config is a partial override of the runtime's root config, not
  // a chain of unrelated configs. Find the root by its builtins_ru.py.
  for (let dir = directory; dir; dir = path.dirname(dir)) {
    const raw = await readFile(path.join(dir, 'rpython.json'));
    if (raw !== undefined) {
      let config;
      try { config = JSON.parse(raw); } catch { config = {}; }
      nearest ??= config;
      const source = await readFile(path.join(dir, 'rpython', 'builtins_ru.py'));
      if (source !== undefined) {
        const builtins = parseBuiltins(source);
        return dictionary({
          keywords: { ...defaults.keywords, ...config?.keywords },
          soft_keywords: { ...defaults.soft_keywords, ...config?.soft_keywords },
          builtins: Object.keys(builtins).length ? builtins : defaults.builtins,
        }, nearest);
      }
    }
    if (dir === path.dirname(dir)) break;
  }
  return dictionary(defaults, nearest);
}

module.exports = { parseBuiltins, loadDictionary, dictionary };
