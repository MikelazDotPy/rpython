"""Подстановка ключевых слов по токенам, без переписывания текста и отступов."""

import ast
import io
import keyword
import token
import tokenize

from .attributes import AttributeAliases
from .config import Config, load_config


def _lines(source):
    """Логические строки с глубиной отступа; скобки и переносы ведёт Python."""
    row = []
    indent = 0
    for item in tokenize.generate_tokens(io.StringIO(source).readline):
        if item.type == token.INDENT:
            indent += 1
        elif item.type == token.DEDENT:
            indent -= 1
        elif item.type in (token.NEWLINE, token.ENDMARKER):
            if row:
                yield indent, row
                row = []
        elif item.type not in (token.NL, token.COMMENT):
            row.append(item)


def _type_alias(row, i, hard):
    """type Имя = ... или type Имя[T] = ...; не трогаем переменную типа 'тип'."""
    return (
        i + 2 < len(row)
        and row[i + 1].type == token.NAME
        and not keyword.iskeyword(hard.get(row[i + 1].string, row[i + 1].string))
        and row[i + 2].string in ("=", "[")
    )


def _changes(source, config):
    hard, soft = config.keywords, config.soft_keywords
    # Уровни вложенности, занятые телами match. В остальных местах case — имя.
    cases = set()
    changes = {}
    for level, row in _lines(source):
        cases = {depth for depth in cases if depth <= level}
        head = soft.get(row[0].string, row[0].string)
        is_match = head == "match" and len(row) > 2 and row[-1].string == ":"
        pattern = head == "case" and level in cases
        if is_match:
            cases.add(level + 1)

        depth = 0
        previous = ""
        for i, item in enumerate(row):
            word = item.string
            if item.type == token.OP:
                if word in ("(", "[", "{"):
                    depth += 1
                elif word in (")", "]", "}"):
                    depth -= 1
                elif word == ":" and not depth:
                    pattern = False
            elif item.type == token.NAME and previous != ".":
                new = hard.get(word, word)
                contextual = soft.get(word)
                if i == 0 and (is_match or pattern):
                    new = head
                elif pattern:
                    if new == "if" and not depth:  # начало guard
                        pattern = False
                    elif contextual == "_":
                        following = row[i + 1].string if i + 1 < len(row) else ""
                        if following not in (".", "=", "("):
                            new = "_"
                elif (contextual == "type" and not depth and previous in ("", ":", ";")
                      and _type_alias(row, i, hard)):
                    new = "type"
                if new != word:
                    line, start = item.start
                    changes.setdefault(line, []).append((start, item.end[1], new))
            previous = word
    return changes


def _original_offset(offset, replacements):
    """Позиция в результате -> позиция в исходнике, в символах либо в байтах."""
    for start, end, new in replacements:
        if offset <= start:
            break
        if offset < start + len(new):
            return min(offset, end)
        offset += end - start - len(new)
    return offset


class Translation:
    def __init__(self, source, config, filename):
        self.filename = str(filename)
        if not isinstance(config, Config):
            config = load_config(config, filename=filename)
        self.lines = source.split("\n")
        try:
            self.changes = _changes(source, config)
        except tokenize.TokenError as error:
            message, (line, column) = error.args
            text = self.lines[line - 1] if 0 < line <= len(self.lines) else ""
            raise SyntaxError(message, (self.filename, line, column + 1, text)) from None
        except SyntaxError as error:
            error.filename = self.filename
            raise

        result = self.lines.copy()
        for line, replacements in self.changes.items():
            original = self.lines[line - 1]
            pieces = []
            pos = 0
            for start, end, new in replacements:
                pieces.extend((original[pos:start], new))
                pos = end
            pieces.append(original[pos:])
            result[line - 1] = "".join(pieces)
        self.python = "\n".join(result)

    def compile(self):
        """И синтаксические ошибки, и исключения указывают на исходный .rpy."""
        try:
            # С реальным путём парсер может взять русскую строку с диска
            # и неверно вычислить позицию ошибки в английском переводе.
            tree = ast.parse(self.python)
        except SyntaxError as error:
            error.filename = self.filename
            if error.lineno and 0 < error.lineno <= len(self.lines):
                error.text = self.lines[error.lineno - 1] + "\n"
            for prefix in ("", "end_"):
                line = getattr(error, prefix + "lineno")
                column = getattr(error, prefix + "offset")
                if column and line in self.changes:
                    original = _original_offset(column - 1, self.changes[line])
                    setattr(error, prefix + "offset", original + 1)
            raise

        # У AST координаты в байтах UTF-8, в отличие от tokenize и SyntaxError.
        byte_changes = {}
        for line, replacements in self.changes.items():
            text = self.lines[line - 1]
            byte_changes[line] = [
                (len(text[:a].encode()), len(text[:b].encode()), new)
                for a, b, new in replacements
            ]
        for node in ast.walk(tree):
            if getattr(node, "lineno", None) in byte_changes and hasattr(node, "col_offset"):
                node.col_offset = _original_offset(node.col_offset, byte_changes[node.lineno])
            if getattr(node, "end_lineno", None) in byte_changes:
                node.end_col_offset = _original_offset(node.end_col_offset, byte_changes[node.end_lineno])
        tree = AttributeAliases().visit(tree)
        try:
            return compile(tree, self.filename, "exec", dont_inherit=True)
        except SyntaxError as error:
            # При компиляции AST (например, return вне функции) CPython
            # отдаёт байтовые позиции, а traceback ожидает номера символов.
            for prefix in ("", "end_"):
                line = getattr(error, prefix + "lineno")
                column = getattr(error, prefix + "offset")
                if column and column > 0 and line and 0 < line <= len(self.lines):
                    before = self.lines[line - 1].encode()[:column - 1]
                    setattr(error, prefix + "offset", len(before.decode(errors="ignore")) + 1)
            raise


def translate(source: str, config=None, *, filename="<rpy>") -> str:
    """Вернуть Python-код; встроенные функции подключаются при выполнении."""
    return Translation(source, config, filename).python
