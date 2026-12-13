"""Подготовка и запуск .rpy без изменения системного builtins."""

import builtins
import sys
import tokenize
from pathlib import Path
from types import ModuleType

from .attributes import HELPER, attribute
from .builtins_ru import BUILTINS
from .translator import Translation


def read_file(path, config=None):
    filename = str(Path(path).resolve())
    with tokenize.open(filename) as stream:
        return Translation(stream.read(), config, filename)


def run_file(path, args=(), *, config=None) -> dict:
    """Запустить программу как __main__, вернуть её глобальное пространство имён."""
    program = read_file(path, config)
    code = program.compile()
    main = ModuleType("__main__")
    main.__file__ = program.filename
    main.__cached__ = None
    main.__builtins__ = vars(builtins) | BUILTINS | {HELPER: attribute}

    old_main, old_argv, old_path = sys.modules["__main__"], sys.argv, sys.path
    try:
        sys.modules["__main__"] = main
        sys.argv = [str(path), *args]
        sys.path = [str(Path(program.filename).parent), *old_path]
        exec(code, vars(main))
        return vars(main)
    finally:
        sys.modules["__main__"], sys.argv, sys.path = old_main, old_argv, old_path
