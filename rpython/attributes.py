"""Русские имена методов без изменения встроенных типов и обычных модулей."""

import ast

from .methods_ru import METHODS


# Не идентификатор Python: локальная переменная в .rpy не затенит это имя.
HELPER = "<rpython.атрибут>"
_NAMES = frozenset(name for names in METHODS.values() for name in names)
_MISSING = object()


def attribute(obj, name):
    """Вернуть обычное свойство или привязанный метод, а не обёртку."""
    cls = obj if type(obj) is type else type(obj)
    # Не обращаемся даже к __hash__ пользовательского метакласса.
    methods = METHODS.get(cls) if type(cls) is type else None
    if methods and name in methods:
        original = getattr(obj, name, _MISSING)
        if original is not _MISSING:
            return original
        name = methods[name]
    return getattr(obj, name)


class AttributeAliases(ast.NodeTransformer):
    """obj.имя -> attribute(obj, 'имя'); obj вычисляется ровно один раз."""

    def visit_Attribute(self, node):
        self.generic_visit(node)
        if not isinstance(node.ctx, ast.Load) or node.attr not in _NAMES:
            return node
        helper = ast.copy_location(ast.Name(id=HELPER, ctx=ast.Load()), node)
        name = ast.copy_location(ast.Constant(value=node.attr), node)
        return ast.copy_location(ast.Call(func=helper, args=[node.value, name], keywords=[]), node)

    def visit_match_case(self, node):
        # В самом образце допустим путь до константы, но не вызов функции.
        if node.guard is not None:
            node.guard = self.visit(node.guard)
        node.body = [self.visit(statement) for statement in node.body]
        return node
