"""Приёмка на уровне исходных .rpy, командной строки и публичного API."""

import builtins
import json
import keyword
from textwrap import dedent
import unittest

from tests.support import ProgramCase, ROOT, cli


class DialectTests(ProgramCase):
    def test_keyword_inventory(self):
        # В CPython 3.12–3.14 списки совпадают: 35 обычных и 4 контекстных.
        cfg = json.loads((ROOT / "rpython.json").read_text(encoding="utf-8"))
        self.assertEqual(set(cfg["keywords"]), set(keyword.kwlist))
        self.assertEqual(len(cfg["keywords"]), 35)
        self.assertEqual(set(cfg["soft_keywords"]), {"match", "case", "type", "_"})
        self.assertEqual(set(cfg["soft_keywords"]), set(keyword.softkwlist))
        aliases = [*cfg["keywords"].values(), *cfg["soft_keywords"].values()]
        self.assertTrue(all(name.isidentifier() for name in aliases))
        self.assertEqual(len(set(aliases)), len(aliases))

    def test_functions_scopes_and_control_flow(self):
        out = self.run_ok("""
            вызовов = 0
            функция счётчик(начало):
                функция шаг():
                    глобально вызовов
                    нелокально начало
                    вызовов += 1
                    начало += 1
                    вернуть начало
                вернуть шаг

            взять = счётчик(1)
            числа = []
            пока Истина:
                число = взять()
                если число == 3:
                    продолжить
                иначе_если число > 4:
                    прервать
                иначе:
                    числа.append(число)
            утвердить_результат = лямбда x: x это не Ничего и (x == [2, 4] или Ложь)
            утверждать утвердить_результат(числа)
            печатать(числа, вызовов)
        """)
        self.assertEqual(out, "[2, 4] 4\n")

    def test_imports_comprehension_generator_and_exceptions(self):
        out = self.run_ok("""
            из contextlib импорт nullcontext как контекст

            класс Стоп(Исключение):
                пропустить

            функция элементы():
                выдать из [x ** 2 для x в диапазон(4) если x != 1]

            с контекст(список(элементы())) как данные:
                удалить данные[0]
                попробовать:
                    вызвать Стоп(сумма(данные))
                кроме Стоп как ошибка:
                    печатать(ошибка)
                наконец:
                    печатать("конец")
        """)
        self.assertEqual(out, "13\nконец\n")

    def test_async(self):
        out = self.run_ok("""
            импорт asyncio
            асинхронно функция ответ():
                вернуть ждать asyncio.sleep(0, result=42)
            печатать(asyncio.run(ответ()))
        """)
        self.assertEqual(out, "42\n")

    def test_literals_comments_and_longer_identifiers(self):
        from rpython import translate

        source = dedent(r'''
            # если Истина: вернуть Ничего
            если_можно = "если печатать('да')"
            строка_документации = """класс
            функция вернуть"""
            шаблон = r'иначе\nдля'
            печатать(если_можно, строка_документации, шаблон)
        ''')
        self.assertEqual(translate(source), source)

    def test_fstring_translates_only_expressions(self):
        out = self.run_ok("""
            значения = [2, 3]
            печатать(f"если {{Истина}}: {сумма(значения) если Истина иначе 0:03d}")
            печатать(f"{'для' если не Ложь иначе 'иначе'}")
        """)
        self.assertEqual(out, "если {Истина}: 005\nдля\n")

    def test_soft_keywords_in_syntax(self):
        out = self.run_ok("""
            тип Вектор = список[целое]
            совпадение [1, 2]:
                случай [1, n] если n > 0:
                    печатать(Вектор.__value__, n)
                случай _:
                    печатать("нет")
        """)
        self.assertEqual(out, "list[int] 2\n")

    def test_soft_keywords_as_regular_names(self):
        from rpython import translate

        source = dedent("""
            тип = 10
            случай = 5
            функция совпадение(тип, случай):
                вернуть тип + случай
            печатать(совпадение(тип, случай))
        """)
        expected = source.replace("функция", "def").replace("вернуть", "return")
        self.assertEqual(translate(source), expected)
        self.assertEqual(self.run_ok(source), "15\n")

    def test_new_soft_names_and_wildcard(self):
        self.config(self.root / "rpython.json", soft_keywords={
            "match": "сравнить", "case": "вариант", "type": "синоним", "_": "иначе_всё",
        })
        out = self.run_ok("""
            иначе_всё = 17
            синоним Число = целое
            сравнить ("ключ", 42):
                вариант ("ключ", иначе_всё):
                    печатать(Число.__value__, иначе_всё)
        """)
        self.assertEqual(out, "<class 'int'> 17\n")

    def test_config_discovery_reload_and_override(self):
        # Указываем только отличия, не копируем таблицу и не меняем оригинал.
        parent = self.root / "rpython.json"
        nearest = self.program.parent / "rpython.json"
        self.config(parent, keywords={"if": "когда"})
        source = "{} Истина: печатать(длина([0]))"
        self.assertEqual(self.run_ok(source.format("когда")), "1\n")
        self.config(nearest, keywords={"if": "ежели"})
        self.assertEqual(self.run_ok(source.format("ежели")), "1\n")
        self.config(nearest, keywords={"if": "коли"})
        self.assertEqual(self.run_ok(source.format("коли")), "1\n")
        self.assertEqual(
            self.run_ok(source.format("когда"), options=("--config", parent)), "1\n"
        )

    def test_config_errors_prevent_execution(self):
        self.write('печатать("нельзя запускать")')
        path = self.root / "rpython.json"
        for changes in [
            {"if": "2 слова"}, {"if": "когда", "while": "когда"}, {"iff": "когда"}
        ]:
            with self.subTest(changes=changes):
                self.config(path, keywords=changes)
                result = cli(self.program)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr)

    def test_builtins_are_aliases_and_can_be_shadowed(self):
        from rpython.builtins_ru import BUILTINS

        for alias, obj in BUILTINS.items():
            with self.subTest(alias=alias):
                self.assertIs(obj, getattr(builtins, obj.__name__))
        out = self.run_ok("""
            импорт builtins
            утверждать печатать это builtins.print
            утверждать список это list
            утверждать длина это len
            длина = лямбда x: 99
            печатать(длина([]), len([]), тип_объекта([]) это list)
        """)
        self.assertEqual(out, "99 0 True\n")

    def test_editing_builtin_name_in_an_isolated_copy(self):
        project = self.isolated_project()
        dictionary = project / "rpython" / "builtins_ru.py"
        source = dictionary.read_text(encoding="utf-8")
        dictionary.write_text(source.replace('"печатать"', '"вывести"'), encoding="utf-8")
        self.write("вывести(длина([1, 2]))")
        result = cli(self.program, cwd=project)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "2\n")

    def test_python_and_imported_modules_are_unchanged(self):
        before = vars(builtins).copy()
        from rpython import run_file, translate

        standard = 'if True:\n    print("если Истина")\n'
        self.assertEqual(translate(standard), standard)
        self.program.with_name("сосед.py").write_text(
            "если = 40\nрезультат = если + 2\n", encoding="utf-8"
        )
        self.assertEqual(self.run_ok("импорт сосед\nпечатать(сосед.результат)"), "42\n")
        self.write("результат = длина([1, 2, 3])")
        self.assertEqual(run_file(self.program)["результат"], 3)
        self.assertEqual(vars(builtins), before)

    def test_argv_and_main(self):
        out = self.run_ok("""
            импорт sys
            если __name__ == "__main__":
                печатать(sys.argv[1:])
        """, "раз два", "--check")
        self.assertEqual(out, "['раз два', '--check']\n")

    def test_check_and_preview_do_not_execute(self):
        source = 'если Истина:\n    вызвать ОшибкаЗначения("не запускать")\n'
        self.run_ok(source, options=("--check",))
        preview = self.run_ok(source, options=("--show-python",))
        self.assertIn("if True:", preview)
        self.assertIn('raise ОшибкаЗначения("не запускать")', preview)
        self.write("если Истина\n    пропустить\n")
        invalid = cli("--check", self.program)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn(self.program.name, invalid.stderr)

    def test_shipped_examples(self):
        examples = sorted((ROOT / "examples").glob("*.rpy"))
        self.assertTrue(examples)
        for example in examples:
            with self.subTest(program=example.name):
                result = cli(example)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
