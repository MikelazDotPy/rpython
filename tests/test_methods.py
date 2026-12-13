"""Методы проверяем через запуск .rpy, а не через внутренний механизм перевода."""

from tests.support import ProgramCase, cli


class MethodTests(ProgramCase):
    def test_dictionary_covers_the_public_api_of_supported_types(self):
        from rpython.methods_ru import METHODS

        checks = []
        for cls, aliases in METHODS.items():
            public = {key for key in dir(cls) if not key.startswith("_")}
            self.assertEqual(set(aliases.values()), public, cls.__name__)
            for alias, name in aliases.items():
                self.assertTrue(alias.isidentifier())
                checks.append(f"утверждать {cls.__name__}.{alias} == {cls.__name__}.{name}")
        self.run_ok("\n".join(checks))

    def test_literal_constructor_and_english_methods(self):
        out = self.run_ok("""
            числа = []
            числа.добавить(3)
            числа.расширить([1, 2])
            числа.удалить(1)
            числа.append(4)
            ещё = список(числа)
            печатать(ещё.извлечь(), ещё, числа, тип_объекта(ещё) это list)
        """)
        self.assertEqual(out, "4 [3, 2] [3, 2, 4] True\n")

    def test_chain_and_fstring(self):
        out = self.run_ok("""
            слова = "раз два".разделить()
            слова.добавить("три")
            печатать(f".добавить: {', '.соединить(слова).верхний_регистр()}")
            печатать("x y".split().извлечь())
        """)
        self.assertEqual(out, ".добавить: РАЗ, ДВА, ТРИ\ny\n")

    def test_same_alias_uses_type_of_receiver(self):
        out = self.run_ok("""
            уникальные = {1}
            значения = [1]
            для коллекция в [уникальные, значения]:
                коллекция.добавить(1)
            результат = неизменяемое_множество(уникальные).объединение({2})
            печатать(значения, длина(уникальные), результат == {1, 2}, тип_объекта(результат) это frozenset)
        """)
        self.assertEqual(out, "[1, 1] 1 True True\n")

    def test_json_and_math_receive_real_values(self):
        out = self.run_ok("""
            импорт json, math
            данные = json.loads('{"sides": [3, 4]}')
            стороны = данные.получить("sides")
            стороны.добавить(math.hypot(*стороны))
            утверждать тип_объекта(данные) это dict и тип_объекта(стороны) это list
            утверждать список(данные.ключи()) == ["sides"]
            печатать(json.dumps(данные), len(стороны) == длина(стороны))
        """)
        self.assertEqual(out, '{"sides": [3, 4, 5.0]} True\n')

    def test_bound_method_and_evaluate_once(self):
        out = self.run_ok("""
            вызовы = 0
            данные = []
            функция взять():
                глобально вызовы
                вызовы += 1
                вернуть данные
            записать = взять().добавить
            утверждать записать.__self__ это данные
            записать(10)
            записать(20)
            взять().добавить(30)
            печатать(вызовы, данные, записать.__name__)
        """)
        self.assertEqual(out, "2 [10, 20, 30] append\n")

    def test_numeric_properties_and_class_method(self):
        out = self.run_ok("""
            число = 3 + 4j
            печатать((42).длина_в_битах(), число.действительная_часть, число.мнимая_часть)
            печатать(словарь.из_ключей(["x", "y"], 0))
        """)
        self.assertEqual(out, "6 3.0 4.0\n{'x': 0, 'y': 0}\n")

    def test_original_names_on_modules_classes_subclasses_and_writes(self):
        self.program.with_name("сосед.py").write_text(
            'добавить = "модуль"\nappend = "ошибка"\n', encoding="utf-8"
        )
        out = self.run_ok("""
            импорт сосед
            класс СвойСписок(list):
                функция добавить(self, x):
                    self.append(2 * x)

            класс Объект:
                добавить = "атрибут"
                append = "английский"

            числа = СвойСписок()
            числа.добавить(10)
            свой = Объект()
            свой.добавить = "запись"
            утверждать свой.добавить == "запись" и свой.append == "английский"
            удалить свой.добавить
            печатать(сосед.добавить, числа, свой.добавить)
        """)
        self.assertEqual(out, "модуль [20] атрибут\n")

    def test_plain_python_does_not_gain_aliases(self):
        from rpython import run_file

        self.write("""
            числа = []
            числа.добавить(1)
        """)
        numbers = run_file(self.program)["числа"]
        self.assertIs(type(numbers), list)
        self.assertEqual(numbers, [1])
        self.assertFalse(hasattr(numbers, "добавить"))
        self.assertFalse(hasattr(list, "добавить"))

    def test_independent_overrides_per_type(self):
        project = self.isolated_project()
        dictionary = project / "rpython" / "methods_ru.py"
        with dictionary.open("a", encoding="utf-8") as file:
            file.write('\nMETHODS[list]["дописать"] = "append"\n')
            file.write('METHODS[set]["дописать"] = "add"\n')
        self.write("""
            числа = []
            разные = множество()
            числа.дописать(7)
            разные.дописать(7)
            печатать(числа, разные)
        """)
        result = cli(self.program, cwd=project)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "[7] {7}\n")
