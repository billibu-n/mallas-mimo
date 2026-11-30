#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validación de CI: datos canónicos + catálogo generado."""
from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import construir  # noqa: E402


def main() -> int:
    fallas: list[str] = []
    datos = sorted((RAIZ / "datos").glob("*.json"))
    if not datos:
        print("ERROR: no hay datos", file=sys.stderr)
        return 1
    ids = set()
    for ruta in datos:
        doc = construir.leer_json(ruta)
        fallas += construir.validar(doc, ruta)
        if doc.get("id") in ids:
            fallas.append(f"{ruta.name}: id repetido")
        ids.add(doc.get("id"))

    indice_ruta = RAIZ / "catalogo" / "indice.json"
    if not indice_ruta.exists():
        fallas.append("falta catalogo/indice.json")
    else:
        indice = construir.leer_json(indice_ruta)
        if indice.get("schema") != "mallas-cl/indice" or indice.get("version") != 1:
            fallas.append("catalogo/indice.json: cabecera inválida")
        vistos = set()
        for m in indice.get("mallas", []):
            if m["id"] in vistos:
                fallas.append(f"índice: malla repetida {m['id']}")
            vistos.add(m["id"])
            for clave in ("archivo", "csv", "xlsx"):
                rel = m.get(clave)
                if not rel:
                    fallas.append(f"índice: {m['id']} sin {clave}")
                elif not (RAIZ / "catalogo" / rel).exists():
                    fallas.append(f"índice: falta catalogo/{rel}")
            if not m.get("fuente", {}).get("url"):
                fallas.append(f"índice: {m['id']} sin fuente")
        if indice.get("total") != len(indice.get("mallas", [])):
            fallas.append("índice: total no coincide con la lista")
        if vistos != ids:
            fallas.append("índice: no coincide con los datos canónicos")

    for rel in ("catalogo/mallas.xlsx", "catalogo/mallas.csv", "catalogo/indice.csv"):
        if not (RAIZ / rel).exists():
            fallas.append(f"falta {rel}")

    try:
        from openpyxl import load_workbook
        wb = load_workbook(RAIZ / "catalogo" / "mallas.xlsx", read_only=True)
        if "Índice" not in wb.sheetnames or len(wb.sheetnames) < 2:
            fallas.append("mallas.xlsx: faltan hojas")
        wb.close()
    except Exception as e:  # pragma: no cover
        fallas.append(f"mallas.xlsx no abre: {e}")

    mallapp = RAIZ / "catalogo" / "uchile" / "ingenieria-civil-mecanica-2021-mallapp.xlsx"
    if not mallapp.exists():
        fallas.append("falta el Excel para Mallapp de Civil Mecánica")
    else:
        try:
            from openpyxl import load_workbook
            wb = load_workbook(mallapp, read_only=True)
            if wb.sheetnames != ["Cursos", "Áreas"]:
                fallas.append(f"Mallapp: hojas {wb.sheetnames}")
            ws = wb["Cursos"]
            cab = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
            faltan = [x for x in ("id", "name", "area", "directas", "sct", "semestre", "year", "preRequisitos") if x not in cab]
            if faltan:
                fallas.append(f"Mallapp: faltan columnas {faltan}")
            if ws.max_row < 2:
                fallas.append("Mallapp: hoja Cursos vacía")
            wb.close()
        except Exception as e:  # pragma: no cover
            fallas.append(f"Mallapp no abre: {e}")

    if fallas:
        for f in fallas:
            print(f"ERROR: {f}", file=sys.stderr)
        return 1
    print(f"OK: {len(datos)} mallas, catálogo y Excel consistentes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
