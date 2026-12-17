from io import BytesIO

from django.test import SimpleTestCase
from openpyxl import load_workbook

from reports.views import generate_excel, safe_excel_value


class ExcelExportSafetyTests(SimpleTestCase):
    def test_formula_like_values_are_escaped(self):
        values = [
            "=1+1",
            "+SUM(A1:A2)",
            "-2+3",
            "@SUM(A1:A2)",
            "  =HYPERLINK(\"https://example.test\",\"open\")",
        ]

        for value in values:
            with self.subTest(value=value):
                self.assertTrue(safe_excel_value(value).startswith("'"))

    def test_generated_workbook_stores_formula_like_input_as_text(self):
        content = generate_excel(
            "Safety Test",
            ["Employee Name"],
            [["=HYPERLINK(\"https://example.test\",\"open\")"]],
        )
        workbook = load_workbook(BytesIO(content), data_only=False)
        cell = workbook.active["A5"]

        self.assertEqual(cell.data_type, "s")
        self.assertTrue(cell.value.startswith("'="))
