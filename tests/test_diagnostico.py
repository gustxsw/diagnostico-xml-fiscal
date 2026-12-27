import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from diagnostico import diagnose

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "exemplos"


class DiagnosticsTest(unittest.TestCase):
    def codes(self, xml):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.xml"
            path.write_text(xml, encoding="utf-8")
            return {finding["codigo"] for finding in diagnose([path])[0]["ocorrencias"]}

    def test_valid(self):
        self.assertEqual(diagnose([EXAMPLES / "01_ok.xml"])[0]["ocorrencias"], [])

    def test_inconsistent(self):
        findings = diagnose([EXAMPLES / "02_inconsistente.xml"])[0]["ocorrencias"]
        self.assertEqual({x["codigo"] for x in findings},
                         {"CAMPO_AUSENTE", "ITEM_REPETIDO", "TOTAL_DIVERGENTE"})

    def test_duplicates_in_batch(self):
        report = diagnose([EXAMPLES / "01_ok.xml", EXAMPLES / "03_duplicado.xml"])
        self.assertTrue(all(x["ocorrencias"][0]["codigo"] == "DOCUMENTO_REPETIDO" for x in report))

    def test_malformed_xml(self):
        self.assertEqual(self.codes("<Documento>"), {"XML_INVALIDO"})

    def test_foreign_xml(self):
        self.assertEqual(self.codes("<NFe/>"), {"MODELO_DESCONHECIDO"})

    def test_dtd_rejected(self):
        self.assertEqual(self.codes('<!DOCTYPE x [<!ENTITY a "x">]><x>&a;</x>'),
                         {"DECLARACAO_PROIBIDA"})

    def test_decimal_nonfinite_invalid(self):
        source = (EXAMPLES / "01_ok.xml").read_text(encoding="utf-8")
        self.assertIn("VALOR_INVALIDO", self.codes(source.replace("12.50", "NaN")))

    def test_large_file(self):
        self.assertEqual(self.codes(" " * 1_000_001), {"LIMITE_ARQUIVO"})

    def test_file_not_found(self):
        with tempfile.TemporaryDirectory() as directory:
            result = diagnose([Path(directory) / "missing.xml"])
            self.assertEqual(result[0]["ocorrencias"][0]["codigo"], "XML_INVALIDO")

    def test_cli_json_and_exit_codes(self):
        for file, expected in [("01_ok.xml", 0), ("02_inconsistente.xml", 1)]:
            process = subprocess.run(
                [sys.executable, str(ROOT / "diagnostico.py"), "--json", str(EXAMPLES / file)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(process.returncode, expected, process.stderr)
            self.assertIsInstance(json.loads(process.stdout), list)

    def test_source_files_not_modified(self):
        path = EXAMPLES / "02_inconsistente.xml"
        before = path.read_bytes()
        diagnose([path])
        self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
