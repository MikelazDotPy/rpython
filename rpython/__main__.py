"""python3 -m rpython [параметры] файл.rpy [аргументы программы]"""

import argparse
import sys
import traceback
from pathlib import Path

from .attributes import attribute
from .config import ConfigError
from .runner import read_file, run_file


def main():
    parser = argparse.ArgumentParser(prog="python3 -m rpython", description="Запуск файлов .rpy")
    parser.add_argument("--config", metavar="PATH", help="явный путь к словарю rpython.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--show-python", action="store_true", help="вывести перевод без запуска")
    mode.add_argument("--check", action="store_true", help="проверить синтаксис без запуска")
    parser.add_argument("file", metavar="FILE.rpy")
    parser.add_argument("args", nargs=argparse.REMAINDER, help="аргументы программы")
    options = parser.parse_args()
    if sys.version_info < (3, 12):
        parser.error("нужен Python 3.12 или новее")
    filename = str(Path(options.file).resolve())
    try:
        if options.show_python:
            sys.stdout.write(read_file(options.file, options.config).python)
        elif options.check:
            read_file(options.file, options.config).compile()
        else:
            run_file(options.file, options.args, config=options.config)
    except (Exception, KeyboardInterrupt) as error:
        # Убираем служебные кадры запуска, сохраняя цепочку вызовов пользователя.
        tb = error.__traceback__
        while tb and tb.tb_frame.f_code.co_filename != filename:
            tb = tb.tb_next
        if tb is None and isinstance(error, (ConfigError, OSError, UnicodeError)):
            print(f"rpython: {error}", file=sys.stderr)
            return 2
        report = traceback.TracebackException(type(error), error, tb)
        report.stack[:] = [
            frame for frame in report.stack if frame.filename != attribute.__code__.co_filename
        ]
        sys.stderr.writelines(report.format())
        return 130 if isinstance(error, KeyboardInterrupt) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
