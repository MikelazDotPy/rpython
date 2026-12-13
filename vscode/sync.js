// Take a portable snapshot for .rpy files outside the project. No Python code is run.
const fs = require('node:fs');
const path = require('node:path');
const { parseBuiltins } = require('./dictionary');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
const config = JSON.parse(read('rpython.json'));
const builtins = parseBuiltins(read('rpython/builtins_ru.py'));
if (!Object.keys(builtins).length) throw new Error('Встроенные имена не найдены');
fs.writeFileSync(path.join(__dirname, 'defaults.json'), JSON.stringify({ ...config, builtins }, null, 2) + '\n');
