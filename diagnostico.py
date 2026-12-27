"""Diagnóstico didático de documentos XML fictícios, sem acesso a serviços."""
import argparse
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

NS = "{urn:demo:erp-fiscal:v1}"
MAX_BYTES = 1_000_000
MONEY = re.compile(r"[0-9]{1,12}(?:\.[0-9]{1,2})?")


def diagnose(paths):
    """Retorna relatório determinístico, sem modificar arquivos."""
    results = []
    for path in paths:
        result = {"arquivo": str(path), "id": None, "ocorrencias": []}
        results.append(result)
        findings = result["ocorrencias"]

        def add(code, message):
            findings.append({"codigo": code, "mensagem": message})

        def required(element, tag, field):
            value = element.findtext(NS + tag, default="").strip()
            if not value:
                add("CAMPO_AUSENTE", field)
            return value

        def money(value, field):
            if not MONEY.fullmatch(value):
                if value:
                    add("VALOR_INVALIDO", field + " deve ser decimal não negativo com até 2 casas.")
                return None
            return Decimal(value)

        try:
            with path.open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                add("LIMITE_ARQUIVO", "Arquivo excede 1 MB.")
                continue
            content = raw.decode("utf-8-sig")
            if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", content, re.I):
                add("DECLARACAO_PROIBIDA", "DTD e declarações de entidade não são aceitas.")
                continue
            root = ET.fromstring(content)
        except (OSError, UnicodeError, ET.ParseError, ValueError):
            add("XML_INVALIDO", "Não foi possível ler XML válido em UTF-8.")
            continue

        if root.tag != NS + "Documento":
            add("MODELO_DESCONHECIDO", "Use somente o modelo sintético deste laboratório.")
            continue

        doc_id = root.get("id", "").strip()
        if not re.fullmatch(r"DEMO-[0-9]{3,8}", doc_id):
            add("ID_INVALIDO", "Identificador esperado: DEMO- seguido de 3 a 8 dígitos.")
        else:
            result["id"] = doc_id

        required(root, "Operacao", "Documento/Operacao")
        model = required(root, "Modelo", "Documento/Modelo")
        if model and model not in {"55-DEMO", "65-DEMO"}:
            add("MODELO_INVALIDO", "Modelo didático esperado: 55-DEMO ou 65-DEMO.")

        items = root.findall(NS + "Itens/" + NS + "Item")
        if not items:
            add("ITENS_AUSENTES", "Nenhum item encontrado.")
        codes, amounts = [], []
        for index, item in enumerate(items, 1):
            field = f"Item {index}"
            code = required(item, "Codigo", field + "/Codigo")
            if code:
                codes.append(code)
            amounts.append(money(required(item, "Valor", field + "/Valor"), field + "/Valor"))
        for code, n in sorted(Counter(codes).items()):
            if n > 1:
                add("ITEM_REPETIDO", f"Código {code} aparece {n} vezes (regra didática).")

        declared = money(required(root, "Total", "Documento/Total"), "Documento/Total")
        if items and declared is not None and all(v is not None for v in amounts):
            calculated = sum(amounts, Decimal("0"))
            if calculated != declared:
                add("TOTAL_DIVERGENTE", f"Informado: {declared:.2f}; calculado: {calculated:.2f}.")

    ids = Counter(r["id"] for r in results if r["id"])
    for result in results:
        if ids[result["id"]] > 1:
            result["ocorrencias"].append({
                "codigo": "DOCUMENTO_REPETIDO",
                "mensagem": f"ID {result['id']} aparece em {ids[result['id']]} arquivos."
            })
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arquivos", nargs="+", type=Path, help="Caminhos de XMLs sintéticos.")
    parser.add_argument("--json", action="store_true", help="Relatório estruturado em stdout.")
    args = parser.parse_args(argv)
    report = diagnose(args.arquivos)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for row in report:
            print(f"{row['arquivo']}: {len(row['ocorrencias'])} ocorrência(s)")
            for item in row["ocorrencias"]:
                print(f"  {item['codigo']}: {item['mensagem']}")
    return int(any(r["ocorrencias"] for r in report))


if __name__ == "__main__":
    sys.exit(main())
