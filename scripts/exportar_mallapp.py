#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exporta una malla de `datos/` al Excel que importa https://mallapp.cl/generar.

Formato observado en el cliente de Mallapp (hoja "Cursos" + hoja "Áreas"):
  Cursos: id,name,area,directas,sct,semestre,year,selected,preRequisitos,duplex,minSCT,code
  Áreas:  name,backgroundColor

- `id` es entero único y `preRequisitos` usa esos ids, no los códigos.
- `semestre` es global (1..N) y `year` = techo(semestre/2).
- `directas` son horas presenciales; esta malla no las publica, así que va 0.
- Mallapp no modela requisitos "o": si un curso tiene un grupo alternativo, se
  usa la primera alternativa y se avisa por consola.

Uso:
  python3 scripts/exportar_mallapp.py \
    datos/uchile-ingenieria-civil-mecanica-2021.json \
    catalogo/uchile/ingenieria-civil-mecanica-2021-mallapp.xlsx
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RAIZ = Path(__file__).resolve().parent.parent
CABECERA = ["id", "name", "area", "directas", "sct", "semestre", "year",
            "selected", "preRequisitos", "duplex", "minSCT", "code"]

# Colores estables por área. Mallapp exige #RRGGBB; el color es sólo visual.
COLORES = {
    "Matemática": "#1F4E79",
    "Física": "#2E75B6",
    "Computación": "#548235",
    "Innovación": "#BF8F00",
    "Biología": "#70AD47",
    "Química": "#C55A11",
    "Gestión": "#7030A0",
    "Mecánica": "#C00000",
    "Formación integral": "#A6A6A6",
    "Práctica": "#FFC000",
    "Titulación": "#7F6000",
    "Electivo": "#00B0F0",
    "Inglés": "#FF66CC",
}
BORDE = Border(*[Side(style="thin", color="B7C9D6")] * 4)


def limpiar(v, maximo=500):
    s = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", str(v if v is not None else ""))[:maximo].strip()
    if s[:1] in ("=", "+", "-", "@", "\t", "\r"):
        s = "'" + s
    return s


def exportar(ruta_json: Path, ruta_xlsx: Path) -> int:
    doc = json.loads(ruta_json.read_text(encoding="utf-8"))
    cursos = doc.get("cursos", [])
    if not cursos:
        print("ERROR: la malla no tiene cursos", file=sys.stderr)
        return 1

    orden = sorted(cursos, key=lambda c: (int(c.get("semestre") or 1), str(c.get("codigo") or "")))
    ids = {str(c["codigo"]): i for i, c in enumerate(orden, 1)}
    areas = []
    for c in orden:
        a = limpiar(c.get("area") or "Sin área", 100)
        if a not in areas:
            areas.append(a)

    wb = Workbook()
    ws = wb.active
    ws.title = "Cursos"
    ws.sheet_view.showGridLines = False
    for col, titulo in enumerate(CABECERA, 1):
        cel = ws.cell(row=1, column=col, value=titulo)
        cel.font = Font(bold=True, color="FFFFFF", size=10)
        cel.fill = PatternFill("solid", fgColor="1F4E79")
        cel.alignment = Alignment(horizontal="center", vertical="center")
        cel.border = BORDE

    avisos = []
    for fila, c in enumerate(orden, 2):
        cod = str(c["codigo"])
        pre = []
        for r in c.get("requisitos", []) or []:
            if str(r) in ids:
                pre.append(ids[str(r)])
        for grupo in c.get("requisitos_o", []) or []:
            alternativas = [str(r) for r in grupo if str(r) in ids]
            if alternativas:
                pre.append(ids[alternativas[0]])
                avisos.append(f"{cod}: requisito 'o' reducido a {alternativas[0]} (Mallapp no modela alternativas)")
        texto_req = str(c.get("requisitos_texto") or "")
        if texto_req and not pre and not texto_req.lower().startswith("sin requisitos"):
            avisos.append(f"{cod}: requisito no ligado a un curso: {texto_req}")
        sct = c.get("sct")
        if sct is None:
            sct = c.get("sct_estimado") or 0
        sem = int(c.get("semestre") or 1)
        year = max(1, (sem + 1) // 2)
        valores = [
            ids[cod], limpiar(c.get("nombre") or cod, 500), limpiar(c.get("area") or "Sin área", 100),
            0, int(sct), sem, year, False,
            ",".join(str(x) for x in pre), "", "", limpiar(cod, 50),
        ]
        for col, v in enumerate(valores, 1):
            cel = ws.cell(row=fila, column=col, value=v)
            cel.border = BORDE
            cel.alignment = Alignment(vertical="top", wrap_text=col in (2, 3))

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:L{len(orden) + 1}"
    for col, ancho in enumerate([7, 62, 20, 10, 7, 10, 7, 9, 18, 9, 9, 16], 1):
        ws.column_dimensions[get_column_letter(col)].width = ancho

    wa = wb.create_sheet("Áreas")
    wa.sheet_view.showGridLines = False
    for col, titulo in enumerate(["name", "backgroundColor"], 1):
        cel = wa.cell(row=1, column=col, value=titulo)
        cel.font = Font(bold=True, color="FFFFFF", size=10)
        cel.fill = PatternFill("solid", fgColor="1F4E79")
        cel.border = BORDE
    for fila, area in enumerate(areas, 2):
        color = COLORES.get(area, "#005C53")
        cel = wa.cell(row=fila, column=1, value=area)
        cel.border = BORDE
        cel2 = wa.cell(row=fila, column=2, value=color)
        cel2.border = BORDE
        cel2.fill = PatternFill("solid", fgColor=color.lstrip("#"))
    wa.column_dimensions["A"].width = 28
    wa.column_dimensions["B"].width = 18

    ruta_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta_xlsx)
    print(f"OK: {ruta_xlsx} · {len(orden)} cursos · {len(areas)} áreas")
    for a in avisos:
        print(f"  aviso: {a}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("json", type=Path)
    ap.add_argument("xlsx", type=Path)
    args = ap.parse_args()
    return exportar(args.json, args.xlsx)


if __name__ == "__main__":
    sys.exit(main())
