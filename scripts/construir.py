#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Construye el catálogo publicado a partir de los JSON de `datos/`.

Genera, para cada malla:
  catalogo/<universidad>/<slug>.json   (copia normalizada, es la que consume Mimo)
  catalogo/<universidad>/<slug>.csv    (UTF-8 con BOM, separador ;)
  catalogo/<universidad>/<slug>.xlsx   (Excel con hoja Malla y Resumen)

Y los índices:
  catalogo/indice.json
  catalogo/indice.csv
  catalogo/mallas.csv
  catalogo/mallas.xlsx

Uso:
  python3 scripts/construir.py            # escribe todo
  python3 scripts/construir.py --check    # valida sin escribir
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import OrderedDict, defaultdict
from datetime import date
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:  # pragma: no cover
    print("Falta openpyxl: pip install -r requirements.txt", file=sys.stderr)
    raise

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
CATALOGO = RAIZ / "catalogo"
HOY = date.today().isoformat()

AZUL = "1F4E79"
AZUL_CLARO = "D9EAF7"
GRIS = "F2F2F2"
BORDE = Border(*[Side(style="thin", color="B7C9D6")] * 4)


def leer_json(ruta: Path):
    with ruta.open(encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=OrderedDict)


def slug_de(doc) -> str:
    uid = doc["universidad"]["id"]
    ident = doc["id"]
    return ident[len(uid) + 1:] if ident.startswith(uid + "-") else ident


def error(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)


def validar(doc, ruta: Path) -> list[str]:
    fallas: list[str] = []
    nombre = ruta.name
    if doc.get("schema") != "mallas-cl/catalogo":
        fallas.append(f"{nombre}: schema distinto de mallas-cl/catalogo")
    if doc.get("version") != 1:
        fallas.append(f"{nombre}: version distinta de 1")
    for campo in ("id", "nombre", "universidad", "carrera", "plan", "fuente", "cursos"):
        if campo not in doc:
            fallas.append(f"{nombre}: falta {campo}")
    if fallas:
        return fallas
    uid = doc["universidad"].get("id", "")
    if not re.fullmatch(r"[a-z0-9-]+", uid):
        fallas.append(f"{nombre}: universidad.id inválido")
    if not re.fullmatch(r"[a-z0-9-]+", doc["id"]):
        fallas.append(f"{nombre}: id inválido")
    cursos = doc["cursos"]
    if not isinstance(cursos, list) or not cursos:
        fallas.append(f"{nombre}: cursos vacío")
        return fallas
    vistos = set()
    for i, c in enumerate(cursos):
        pref = f"{nombre}: curso {i + 1}"
        for campo in ("codigo", "nombre", "semestre", "sct", "requisitos", "requisitos_o", "tipo"):
            if campo not in c:
                fallas.append(f"{pref}: falta {campo}")
        cod = str(c.get("codigo", "")).strip()
        if not cod:
            fallas.append(f"{pref}: código vacío")
        elif cod in vistos:
            fallas.append(f"{pref}: código repetido {cod}")
        vistos.add(cod)
        sem = c.get("semestre")
        if not isinstance(sem, int) or not (1 <= sem <= doc["plan"].get("semestres", 99)):
            fallas.append(f"{pref}: semestre fuera de rango ({sem})")
        sct = c.get("sct")
        if sct is not None and (not isinstance(sct, int) or sct < 0):
            fallas.append(f"{pref}: sct inválido ({sct})")
        for r in c.get("requisitos", []):
            if r not in vistos and not any(x.get("codigo") == r for x in cursos):
                fallas.append(f"{pref}: requisito inexistente {r}")
        for grupo in c.get("requisitos_o", []):
            if not isinstance(grupo, list) or not grupo:
                fallas.append(f"{pref}: requisitos_o inválido")
                continue
            for r in grupo:
                if r not in vistos and not any(x.get("codigo") == r for x in cursos):
                    fallas.append(f"{pref}: requisito_o inexistente {r}")
    ids = [c["codigo"] for c in cursos]
    if len(ids) != len(set(ids)):
        fallas.append(f"{nombre}: hay códigos repetidos")
    return fallas


def normalizar(doc):
    doc = json.loads(json.dumps(doc, ensure_ascii=False), object_pairs_hook=OrderedDict)
    cursos = doc["cursos"]
    oficiales = [c["sct"] for c in cursos if c.get("sct") is not None]
    estimados = [c.get("sct_estimado", 0) or 0 for c in cursos if c.get("sct") is None]
    plan = doc["plan"]
    plan["cursos"] = len(cursos)
    if len(oficiales) == len(cursos):
        plan["sctTotal"] = sum(oficiales)
        plan["creditosOficiales"] = True
    else:
        plan["sctTotal"] = None
        plan["sctTotalEstimado"] = sum(estimados)
        plan["creditosOficiales"] = False
    doc["archivo"] = f"{doc['universidad']['id']}/{slug_de(doc)}.json"
    return doc


def escribir_json(ruta: Path, doc) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")


def requisitos_texto(c) -> str:
    """Texto de requisitos para CSV y Excel.

    Si la malla trae el requisito escrito a mano, ese texto manda: los códigos de
    `requisitos`/`requisitos_o` son la versión evaluable por Mimo y pueden estar
    reducidos a los cursos que existen en la propia malla.
    """
    literal = (c.get("requisitos_texto") or "").strip()
    if literal:
        return literal
    partes = []
    if c.get("requisitos"):
        partes.append(", ".join(c["requisitos"]))
    for grupo in c.get("requisitos_o", []):
        partes.append(" o ".join(grupo))
    return " · ".join(partes)


def escribir_csv(ruta: Path, filas, cabecera) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow(cabecera)
        w.writerows(filas)


def fila_curso(c):
    return [
        c["codigo"], c["nombre"], c["semestre"],
        "" if c.get("sct") is None else c["sct"],
        "" if c.get("sct_estimado") is None else c["sct_estimado"],
        requisitos_texto(c), c.get("tipo", ""), c.get("area", ""),
    ]


def estilo_cabecera(ws, fila: int, ncols: int) -> None:
    for col in range(1, ncols + 1):
        cel = ws.cell(row=fila, column=col)
        cel.font = Font(bold=True, color="FFFFFF", size=10)
        cel.fill = PatternFill("solid", fgColor=AZUL)
        cel.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cel.border = BORDE


def anchos(ws, valores) -> None:
    for i, ancho in enumerate(valores, 1):
        ws.column_dimensions[get_column_letter(i)].width = ancho


def libro_malla(doc) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "Malla"
    ws.sheet_view.showGridLines = False
    ws["A1"] = f"Malla de {doc['carrera']['nombre']}"
    ws["A1"].font = Font(bold=True, size=15, color=AZUL)
    ws["A2"] = f"{doc['universidad']['nombre']} · {doc['plan'].get('anio', '')} · {doc['plan']['semestres']} semestres"
    ws["A2"].font = Font(size=10, color="404040")
    ws["A3"] = f"Fuente: {doc['fuente'].get('url', '')}"
    ws["A3"].font = Font(size=9, color="0563C1", underline="single")
    ws["A3"].hyperlink = doc["fuente"].get("url", "")
    ws["A4"] = "Datos: CC BY 4.0 · Catálogo mallas-mimo · https://github.com/billibu-n/mallas-mimo"
    ws["A4"].font = Font(size=9, color="666666")
    encabezado = ["Semestre", "Código", "Nombre", "SCT", "Requisitos", "Tipo", "Área"]
    fila = 6
    for i, t in enumerate(encabezado, 1):
        ws.cell(row=fila, column=i, value=t)
    estilo_cabecera(ws, fila, len(encabezado))
    ws.freeze_panes = "A7"
    for j, c in enumerate(sorted(doc["cursos"], key=lambda x: (x["semestre"], x["codigo"])), fila + 1):
        vals = [c["semestre"], c["codigo"], c["nombre"], c.get("sct") if c.get("sct") is not None else c.get("sct_estimado", ""),
                requisitos_texto(c), c.get("tipo", ""), c.get("area", "")]
        for i, v in enumerate(vals, 1):
            cel = ws.cell(row=j, column=i, value=v)
            cel.border = BORDE
            cel.alignment = Alignment(vertical="top", wrap_text=i in (3, 5, 7))
            if j % 2 == 0:
                cel.fill = PatternFill("solid", fgColor=GRIS)
    ws.auto_filter.ref = f"A6:G{fila + len(doc['cursos'])}"
    anchos(ws, [10, 18, 58, 8, 42, 16, 22])

    rs = wb.create_sheet("Resumen")
    rs.sheet_view.showGridLines = False
    rs["A1"] = "Resumen por semestre"
    rs["A1"].font = Font(bold=True, size=13, color=AZUL)
    rs["A3"] = "Semestre"; rs["B3"] = "Cursos"; rs["C3"] = "SCT"
    estilo_cabecera(rs, 3, 3)
    por_sem = defaultdict(lambda: [0, 0])
    for c in doc["cursos"]:
        sct = c.get("sct") if c.get("sct") is not None else c.get("sct_estimado", 0)
        por_sem[c["semestre"]][0] += 1
        por_sem[c["semestre"]][1] += sct or 0
    fila = 4
    for sem in sorted(por_sem):
        rs.cell(row=fila, column=1, value=sem)
        rs.cell(row=fila, column=2, value=por_sem[sem][0])
        rs.cell(row=fila, column=3, value=por_sem[sem][1])
        fila += 1
    rs.cell(row=fila, column=1, value="Total").font = Font(bold=True)
    rs.cell(row=fila, column=2, value=len(doc["cursos"])).font = Font(bold=True)
    rs.cell(row=fila, column=3, value=sum(v[1] for v in por_sem.values())).font = Font(bold=True)
    rs.cell(row=fila + 2, column=1, value="Créditos oficiales")
    rs.cell(row=fila + 2, column=2, value="Sí" if doc["plan"].get("creditosOficiales") else "No (SCT estimados)")
    if doc.get("nota"):
        rs.cell(row=fila + 4, column=1, value=doc["nota"])
        rs.merge_cells(start_row=fila + 4, start_column=1, end_row=fila + 4, end_column=7)
        rs.cell(row=fila + 4, column=1).alignment = Alignment(wrap_text=True, vertical="top")
    anchos(rs, [16, 22, 10])
    return wb


def libro_global(docs) -> Workbook:
    wb = Workbook()
    idx = wb.active
    idx.title = "Índice"
    idx.sheet_view.showGridLines = False
    idx["A1"] = "Catálogo de mallas universitarias de Chile"
    idx["A1"].font = Font(bold=True, size=16, color=AZUL)
    idx["A2"] = "Datos CC BY 4.0 · Código MIT · https://github.com/billibu-n/mallas-mimo"
    idx["A2"].font = Font(size=9, color="666666")
    cab = ["Universidad", "Carrera", "Año", "Semestres", "Cursos", "SCT", "Créditos oficiales", "JSON", "CSV", "XLSX"]
    for i, t in enumerate(cab, 1):
        idx.cell(row=4, column=i, value=t)
    estilo_cabecera(idx, 4, len(cab))
    idx.freeze_panes = "A5"
    for r, d in enumerate(docs, 5):
        sct = d["plan"].get("sctTotal") or d["plan"].get("sctTotalEstimado") or 0
        vals = [d["universidad"]["nombre"], d["carrera"]["nombre"], d["plan"].get("anio", ""),
                d["plan"]["semestres"], len(d["cursos"]), sct,
                "Sí" if d["plan"].get("creditosOficiales") else "No (estimado)",
                d["archivo"], d["archivo"].replace(".json", ".csv"), d["archivo"].replace(".json", ".xlsx")]
        for i, v in enumerate(vals, 1):
            cel = idx.cell(row=r, column=i, value=v)
            cel.border = BORDE
            cel.alignment = Alignment(vertical="top", wrap_text=i in (1, 2))
            if i >= 8:
                cel.hyperlink = v
                cel.font = Font(color="0563C1", underline="single", size=9)
        idx.row_dimensions[r].height = 30
    anchos(idx, [38, 42, 8, 11, 9, 8, 18, 52, 52, 52])
    idx.auto_filter.ref = f"A4:J{4 + len(docs)}"

    for d in docs:
        nombre = re.sub(r"[\[\]:*?/\\]", "", d["carrera"]["nombre"])[:31] or "Malla"
        base = nombre
        n = 2
        while nombre in wb.sheetnames:
            suf = f" {n}"
            nombre = (base[:31 - len(suf)] + suf)
            n += 1
        ws = wb.create_sheet(nombre)
        ws.sheet_view.showGridLines = False
        ws["A1"] = f"{d['carrera']['nombre']} · {d['universidad']['sigla']}"
        ws["A1"].font = Font(bold=True, size=13, color=AZUL)
        ws["A2"] = f"{d['plan'].get('anio', '')} · {d['plan']['semestres']} semestres · {len(d['cursos'])} cursos"
        enc = ["Semestre", "Código", "Nombre", "SCT", "Requisitos", "Tipo"]
        for i, t in enumerate(enc, 1):
            ws.cell(row=4, column=i, value=t)
        estilo_cabecera(ws, 4, len(enc))
        ws.freeze_panes = "A5"
        for r, c in enumerate(sorted(d["cursos"], key=lambda x: (x["semestre"], x["codigo"])), 5):
            vals = [c["semestre"], c["codigo"], c["nombre"],
                    c.get("sct") if c.get("sct") is not None else c.get("sct_estimado", ""),
                    requisitos_texto(c), c.get("tipo", "")]
            for i, v in enumerate(vals, 1):
                cel = ws.cell(row=r, column=i, value=v)
                cel.border = BORDE
                cel.alignment = Alignment(vertical="top", wrap_text=i in (3, 5))
        anchos(ws, [10, 18, 58, 8, 42, 16])
        ws.auto_filter.ref = f"A4:F{4 + len(d['cursos'])}"
    return wb


def construir() -> int:
    rutas = sorted(DATOS.glob("*.json"))
    if not rutas:
        error("no hay JSON en datos/")
        return 1
    docs, fallas, ids = [], [], set()
    for ruta in rutas:
        doc = leer_json(ruta)
        fallas += validar(doc, ruta)
        if doc.get("id") in ids:
            fallas.append(f"{ruta.name}: id repetido {doc.get('id')}")
        ids.add(doc.get("id"))
        docs.append(normalizar(doc))
    if fallas:
        for f in fallas:
            error(f)
        return 1
    docs.sort(key=lambda d: (d["universidad"]["nombre"], d["carrera"]["nombre"]))

    for d in docs:
        u = d["universidad"]["id"]
        base = CATALOGO / u / slug_de(d)
        escribir_json(base.with_suffix(".json"), d)
        escribir_csv(base.with_suffix(".csv"),
                     [fila_curso(c) for c in sorted(d["cursos"], key=lambda x: (x["semestre"], x["codigo"]))],
                     ["codigo", "nombre", "semestre", "sct", "sct_estimado", "requisitos", "tipo", "area"])
        libro_malla(d).save(base.with_suffix(".xlsx"))

    universidades = []
    for uid in sorted({d["universidad"]["id"] for d in docs}):
        m = [d for d in docs if d["universidad"]["id"] == uid]
        universidades.append(OrderedDict([
            ("id", uid), ("nombre", m[0]["universidad"]["nombre"]), ("sigla", m[0]["universidad"].get("sigla", "")),
            ("pais", m[0]["universidad"].get("pais", "Chile")), ("mallas", len(m)),
        ]))
    carreras = []
    for nombre in sorted({d["carrera"]["nombre"] for d in docs}):
        carreras.append(OrderedDict([("nombre", nombre), ("mallas", sum(1 for d in docs if d["carrera"]["nombre"] == nombre))]))

    indice = OrderedDict([
        ("schema", "mallas-cl/indice"), ("version", 1), ("generado", HOY),
        ("licencia", "CC-BY-4.0"), ("total", len(docs)),
        ("universidades", universidades), ("carreras", carreras),
        ("mallas", [OrderedDict([
            ("id", d["id"]), ("nombre", d["nombre"]), ("universidad", d["universidad"]["nombre"]),
            ("universidadId", d["universidad"]["id"]), ("carrera", d["carrera"]["nombre"]),
            ("anio", d["plan"].get("anio")), ("planVersion", d["plan"].get("version")), ("semestres", d["plan"]["semestres"]),
            ("cursos", len(d["cursos"])), ("sctTotal", d["plan"].get("sctTotal")),
            ("sctTotalEstimado", d["plan"].get("sctTotalEstimado")),
            ("creditosOficiales", bool(d["plan"].get("creditosOficiales"))),
            ("completa", bool(d["plan"].get("completa", True))),
            ("notaPlan", d["plan"].get("nota", "")),
            ("archivo", d["archivo"]), ("csv", d["archivo"].replace(".json", ".csv")),
            ("xlsx", d["archivo"].replace(".json", ".xlsx")),
            ("fuente", {"url": d["fuente"].get("url", ""), "tipo": d["fuente"].get("tipo", "")}),
        ]) for d in docs]),
    ])
    escribir_json(CATALOGO / "indice.json", indice)
    escribir_csv(CATALOGO / "indice.csv",
                 [[d["universidad"]["nombre"], d["carrera"]["nombre"], d["plan"].get("anio", ""), d["plan"]["semestres"],
                   len(d["cursos"]), d["plan"].get("sctTotal") or d["plan"].get("sctTotalEstimado") or "",
                   "Sí" if d["plan"].get("creditosOficiales") else "No",
                   d["archivo"], d["archivo"].replace(".json", ".csv"), d["archivo"].replace(".json", ".xlsx")]
                  for d in docs],
                 ["universidad", "carrera", "anio", "semestres", "cursos", "sct_total", "creditos_oficiales", "json", "csv", "xlsx"])
    filas = []
    for d in docs:
        for c in sorted(d["cursos"], key=lambda x: (x["semestre"], x["codigo"])):
            filas.append([d["id"], d["universidad"]["nombre"], d["carrera"]["nombre"]] + fila_curso(c))
    escribir_csv(CATALOGO / "mallas.csv", filas,
                 ["malla_id", "universidad", "carrera", "codigo", "nombre", "semestre", "sct", "sct_estimado", "requisitos", "tipo", "area"])
    libro_global(docs).save(CATALOGO / "mallas.xlsx")

    print(f"OK: {len(docs)} mallas, {sum(len(d['cursos']) for d in docs)} cursos")
    for d in docs:
        print(f"  - {d['id']}: {len(d['cursos'])} cursos, {d['plan'].get('sctTotal') or d['plan'].get('sctTotalEstimado')} SCT")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="valida los datos sin escribir el catálogo")
    args = ap.parse_args()
    if args.check:
        rutas = sorted(DATOS.glob("*.json"))
        fallas = []
        ids = set()
        for ruta in rutas:
            doc = leer_json(ruta)
            fallas += validar(doc, ruta)
            if doc.get("id") in ids:
                fallas.append(f"{ruta.name}: id repetido")
            ids.add(doc.get("id"))
        if fallas:
            for f in fallas:
                error(f)
            return 1
        print(f"OK: {len(rutas)} mallas válidas")
        return 0
    return construir()


if __name__ == "__main__":
    sys.exit(main())
