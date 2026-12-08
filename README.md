# mallas-mimo

Catálogo estático de mallas universitarias chilenas, en JSON, CSV y Excel, publicado en GitHub Pages y pensado para que [Mimo](https://github.com/billibu-n/Mimo) pueda explorarlo e importar una malla sin depender de archivos sueltos.

- **Catálogo publicado:** <https://billibu-n.github.io/mallas-mimo/>
- **Índice para máquinas:** <https://billibu-n.github.io/mallas-mimo/catalogo/indice.json>
- **Excel de todo el catálogo:** <https://billibu-n.github.io/mallas-mimo/catalogo/mallas.xlsx>
- **CSV de todo el catálogo:** <https://billibu-n.github.io/mallas-mimo/catalogo/mallas.csv>

## Cobertura actual

| Universidad | Carrera | Plan | Semestres | Entradas | SCT | Calidad |
|---|---|---|---:|---:|---:|---|
| Universidad de Chile | Geofísica con mención en Atmósfera | v5 | 9 | 56 | 333 | completa |
| Universidad de Chile | Geofísica con mención en Tierra Sólida | v5 | 9 | 56 | 333 | completa |
| Universidad de Chile | Geología | v5 | 11 | 59 | 375 | completa |
| Universidad de Chile | Ingeniería Civil Eléctrica | v5 | 10 | 53 | 396 | completa |
| Universidad de Chile | Ingeniería Civil Industrial | v5 | 9 | 49 | 358 | completa |
| Universidad de Chile | Ingeniería Civil Matemática | v5 | 11 | 48 | 372 | completa |
| Universidad de Chile | Ingeniería Civil Mecánica | 2021 | 11 | 65 | 351 | completa |
| Universidad de Chile | Ingeniería Civil Química | v5 | 10 | 57 | 384 | completa |
| Universidad de Chile | Ingeniería Civil [Estructuras, Construcción y Geotecnia] | v5 | 8 | 59 | 371 | completa |
| Universidad de Chile | Ingeniería Civil [Hidráulica, Sanitaria y Ambiental] | v5 | 9 | 59 | 371 | completa |
| Universidad de Chile | Ingeniería Civil [Transporte] | v5 | 9 | 58 | 357 | completa |
| Universidad de Chile | Ingeniería Civil de Minas | v5 | 11 | 59 | 387 | completa |
| Universidad de Chile | Ingeniería Civil en Biotecnología | v5 | 10 | 56 | 375 | completa |
| Universidad de Chile | Ingeniería Civil en Computación | v5 | 8 | 50 | 365 | completa |
| Universidad de Chile | Psicología | v7 | 5 | 42 | 288 | completa |
| Universidad de Concepción | Ingeniería Civil Informática | 2025 (Malla 2025) | 10 | 53 | 318 | referencia |
| Universidad de Santiago de Chile | Ingeniería Civil en Informática | 2026 (Plan común) | 10 | 52 | 312 | referencia |

El catálogo cubre **17 mallas**: las **14 de Título Profesional de la FCFM** (incluidas Geofísica y Geología, que están en el mismo apartado), **Psicología** de la FACSO, y dos mallas de **referencia** de UdeC y USACH.

Las 12 mallas nuevas de la FCFM se transcriben de la **versión 5** del catálogo Ucampus. Esa fuente no publica el año de cada plan: queda en `null` y la versión se guarda en `plan.version`. Los prerrequisitos de curso a curso **sí están publicados**: viven en los atributos `data-src`/`data-dst` de cada tarjeta de la malla y son los que dibujan sus líneas (ver [Prerrequisitos](#prerrequisitos)).

### Límites que conviene saber

- **Ingeniería Civil Mecánica (UChile)** es la transcripción completa de la malla oficial (imagen de junio de 2026 aportada por el dueño del repositorio): 11 semestres en tres etapas —plan común I-IV, licenciatura V-VIII y especialidad IX-XI—, 65 entradas, 351 SCT, requisitos explícitos tarjeta por tarjeta y actividades de formación integral y electivos agrupados con códigos internos `FI-xx` y `ELE-xx`. Los requisitos con alternativas se guardan literales en `requisitos_texto` y, para que Mimo pueda evaluarlos, se reducen en `requisitos`/`requisitos_o` a los códigos que existen en la misma malla.
- **Ingeniería Civil en Computación (UChile)** tiene 43 cursos con código y 7 entradas agregadas que representan los grupos de electivos, formación integral y núcleo de gestión de la malla de Título Profesional (50 entradas, 365 SCT). No son cursos individuales: agrupan los SCT que Ucampus no detalla.
- **Psicología (UChile)** tiene 27 cursos con código y 15 bloques agregados (formación profesional, actividades prácticas, líneas, seminarios, práctica y transversal) que la malla lista sin individualizar (42 entradas, 288 SCT). Tampoco son cursos individuales.
- **Los 12 planes nuevos de la FCFM** (Geofísica, Geología y las ingenierías civiles) tienen cursos, niveles y SCT oficiales. Sus prerrequisitos se leen del grafo de la malla y se van incorporando por carrera: hoy solo **Ingeniería Civil Eléctrica** los trae completos (36 cursos con requisitos y 60 aristas); el resto sigue con `requisitos` vacío hasta su tanda.
- **Ucampus ubica algunos trabajos de título o memoria en niveles iniciales** (por ejemplo, Eléctrica). Se conserva la posición de la fuente para no inventar; si tienes la malla oficial en PDF, se puede corregir.
- **UdeC y USACH** publican la malla como PDF con nombres y semestres, pero **sin códigos de curso ni créditos SCT**. Los códigos `UDEC-ICI-xx` y `USACH-ICI-xx` son internos de este catálogo y los 6 SCT por curso son una **estimación**. Se marcan como **referencia** (`"completa": false`) y el Excel lo advierte.
- Las entradas agregadas usan códigos internos (`ELE-*`, `FI-*`, `PSI-*`) y un campo `requisitos_texto` que aclara que no son cursos individuales. Sirven para que el total de SCT del plan cuadre y para que Mimo dibuje el bloque; si la universidad publica el detalle, se reemplazan por los cursos reales.

## Prerrequisitos

La malla de Ucampus dibuja una línea por cada requisito, pero no las escribe: cada tarjeta
lleva `data-codigo`, `data-src` (lo que necesita) y `data-dst` (lo que habilita), y su script
incrustado convierte esos atributos en flechas con `LeaderLine`. Leerlos entrega el grafo
exacto, sin interpretar la imagen.

- **Lo que el grafo sí da**: qué cursos exigen cuáles, todos a la vez (varias entradas en
  `data-src` = se exigen todas), y la referencia bidireccional ya resuelta.
- **Lo que no da**: las alternativas («A o B»). Cuando la malla las colapsa en un solo
  código, la forma oficial está en el PDF de cada programa, en la línea **Requisitos**, con
  las opciones separadas por `/`.
- **Tampoco da los umbrales por créditos** (por ejemplo, «270 créditos aprobados»): esos
  solo aparecen en el PDF del programa.
- **Los niveles de Ucampus no son de fiar para ubicar ramos** (pone memorias de título en
  niveles iniciales). Sirven para los requisitos, no para el orden de la malla.

Cada carrera se contrasta con los PDF de sus cursos: de 41 programas disponibles en
Eléctrica, 37 coinciden literalmente con el grafo y el resto coincide al leer la línea
(los códigos suelen venir antes de la palabra «Requisitos»); ninguno lo contradice.

Ninguna malla reemplaza a la malla oficial de la universidad. Si hay diferencias, manda la fuente oficial.

## Formato

### JSON de una malla

```json
{
  "schema": "mallas-cl/catalogo",
  "version": 1,
  "id": "uchile-ingenieria-civil-mecanica-2021",
  "nombre": "Ingeniería Civil Mecánica",
  "universidad": {"id": "uchile", "nombre": "Universidad de Chile", "sigla": "UChile", "pais": "Chile"},
  "carrera": {"nombre": "Ingeniería Civil Mecánica", "grado": "Licenciatura en Ciencias de la Ingeniería", "titulo": "Ingeniero Civil Mecánico"},
  "plan": {"anio": 2021, "version": "Malla 2021", "semestres": 11, "jornada": "diurna", "sctTotal": 351, "creditosOficiales": true},
  "etapas": [{"nombre": "Plan común", "desde": 1, "hasta": 4}, {"nombre": "Licenciatura", "desde": 5, "hasta": 8}, {"nombre": "Especialidad", "desde": 9, "hasta": 11}],
  "fuente": {"url": "https://...", "consultado": "2026-11-30", "tipo": "oficial", "nota": "..."},
  "licencia": "CC-BY-4.0",
  "cursos": [{
    "codigo": "MA1001",
    "nombre": "Introducción al Cálculo",
    "semestre": 1,
    "sct": 6,
    "requisitos": [],
    "requisitos_o": [],
    "requisitos_texto": "Sin requisitos",
    "tipo": "obligatorio",
    "area": "Matemática"
  }]
}
```

Campos de curso:

| Campo | Tipo | Nota |
|---|---|---|
| `codigo` | texto | único dentro de la malla |
| `codigo_alt` | texto | código alternativo oficial, si la malla publica dos |
| `nombre` | texto | nombre de la asignatura |
| `semestre` | entero | 1..N; es el nivel que dibuja Mimo |
| `sct` | entero o `null` | créditos SCT oficiales |
| `sct_estimado` | entero | solo si `sct` es `null`; se usa para ordenar y sumar, no es oficial |
| `requisitos` | lista | códigos que se exigen todos |
| `requisitos_o` | lista de listas | grupos donde basta uno |
| `requisitos_texto` | texto | requisito no ligado a un curso (por ejemplo, “270 créditos”) |
| `tipo` | texto | `obligatorio`, `electivo`, `practica`, `tesis`, `formacion-integral`, `complementario` |
| `area` | texto | agrupación para el CSV y el resumen |

`plan` puede traer `etapas`: una lista de `{nombre, desde, hasta}` que describe los tramos de la malla (plan común, licenciatura, especialidad). Es informativa: Mimo dibuja por `semestre`.

### CSV

Cada malla tiene su `.csv` y el catálogo completo está en `catalogo/mallas.csv`. Los CSV van en **UTF-8 con BOM** y separador **`;`** para que Excel en español los abra en columnas. Columnas:

```text
codigo;nombre;semestre;sct;sct_estimado;requisitos;tipo;area
```

### Excel

Cada malla tiene su `.xlsx` con dos hojas: **Malla** (tabla filtrable, fila congelada y fuente enlazada) y **Resumen** (cursos y SCT por semestre). `catalogo/mallas.xlsx` trae el índice y una hoja por malla.

Los Excel se generan con `openpyxl`; no se editan a mano.

### Excel para Mallapp

El generador de [Mallapp](https://mallapp.cl/generar) importa un `.xlsx` con dos hojas:
**Cursos** (`id,name,area,directas,sct,semestre,year` obligatorias, más las opcionales
`selected,preRequisitos,duplex,minSCT,code`) y **Áreas** (`name,backgroundColor`). Para
Ingeniería Civil Mecánica está publicado:

- <https://billibu-n.github.io/mallas-mimo/catalogo/uchile/ingenieria-civil-mecanica-2021-mallapp.xlsx>

Se genera con:

```bash
python3 scripts/exportar_mallapp.py \
  datos/uchile-ingenieria-civil-mecanica-2021.json \
  catalogo/uchile/ingenieria-civil-mecanica-2021-mallapp.xlsx
```

Se importó en `mallapp.cl/generar` y quedó con **65 cursos y 13 áreas**. Tres límites del
formato de Mallapp: `directas` (horas presenciales) va en 0 porque la malla no las publica;
`year` se calcula como `techo(semestre/2)`; y Mallapp no modela requisitos alternativos, así
que se usa la primera alternativa de cada grupo (`ME4160 → MA3701`, `IN3301 → MA3403`,
`IN4273 → MA3701` y `ME4901 → ME4110`). El requisito de 270 créditos de `ME6908` tampoco se
puede expresar y queda sólo como nota en el JSON de origen.

## Estructura del repositorio

```text
datos/                 fuente de verdad, un JSON por malla
catalogo/              lo que se publica (JSON, CSV y XLSX)
  indice.json          índice de universidades, carreras y mallas
  indice.csv
  mallas.csv
  mallas.xlsx
  <universidad>/<slug>.{json,csv,xlsx}
scripts/construir.py   valida datos/ y regenera catalogo/
scripts/exportar_mallapp.py  exporta una malla al Excel de mallapp.cl/generar
scripts/validar.py     verificación para CI
assets/                catálogo web (HTML, CSS y JS sin bundler)
index.html             catálogo navegable de GitHub Pages
```

## Cómo agregar una malla

1. Copia un JSON de `datos/` y ajusta `id`, `universidad`, `carrera`, `plan`, `fuente` y `cursos`.
2. Usa códigos oficiales cuando existan. Si la fuente no los publica, inventa un prefijo estable (`UDEC-ICI-01`) y déjalo anotado en `fuente.nota`.
3. Si la fuente no publica SCT, deja `"sct": null` y agrega `"sct_estimado": 6`. No mezcles ambos.
4. Ejecuta:

```bash
python3 -m pip install -r requirements.txt
python3 scripts/construir.py
python3 scripts/validar.py
```

5. Revisa que el `.xlsx` abra en Excel o LibreOffice y que el JSON valide.
6. Haz un commit con la malla nueva y los archivos generados.

## Integración con Mimo

Mimo es una SPA en JavaScript vanilla que corre desde `file://` y dentro de Tauri. El catálogo se consume con `fetch` desde GitHub Pages; el único punto de configuración es `CATALOGO_URL` en `app/js/bloques/malla/catalogo.js`:

```js
var CATALOGO_URL = "https://billibu-n.github.io/mallas-mimo/catalogo/";
```

La vista **Malla → Catálogo** lista el índice, filtra por universidad y carrera, ordena y permite importar una malla. Si no hay red o el catálogo no responde, muestra un estado vacío con el motivo y un botón **Reintentar**; no se rompe ni borra la malla que ya tengas.

La importación descarga el JSON, lo convierte al esquema `mimo.malla` documentado en [`docs/ESQUEMA.md`](https://github.com/billibu-n/Mimo/blob/t/beta-10/docs/ESQUEMA.md) y reemplaza la malla actual después de confirmar y de guardar un respaldo, igual que la importación desde archivo.

## Fuentes oficiales

Para los planes de la FCFM se usó la sección **Título Profesional** del
[catálogo de cursos por carrera](https://ucampus.uchile.cl/m/fcfm_catalogo/cursos_por_carreras).
Los grupos de electivos y formación integral que Ucampus no individualiza se representan como
entradas agregadas, con su código interno y sus SCT.

| Malla | Fuente |
|---|---|
| UChile · Ingeniería Civil Mecánica 2021 | [Ficha de la carrera](https://ingcivil.uchile.cl/carreras/4976/ingenieria-civil-mecanica) · [catálogo Ucampus](https://ucampus.uchile.cl/m/fcfm_catalogo/mallas?carr_codigo=18) · malla oficial en JPG (junio de 2026) aportada por el dueño del repositorio |
| UChile · Ingeniería Civil en Computación | [Ucampus FCFM, plan 5](https://ucampus.uchile.cl/m/fcfm_catalogo/mallas?carr_codigo=41&c_plan=5) |
| UChile · Psicología | [Ucampus FACSO, plan 7](https://ucampus.uchile.cl/m/facso_catalogo/mallas?carr_codigo=286) |
| UChile · Título Profesional FCFM (12 planes) | [Catálogo por carrera](https://ucampus.uchile.cl/m/fcfm_catalogo/cursos_por_carreras), versión 5; cada JSON guarda su `carr_codigo` exacto en `fuente.url` |
| UChile · Psicología | [Ucampus FACSO, plan 7](https://ucampus.uchile.cl/m/facso_catalogo/mallas?carr_codigo=286) |
| UdeC · Ingeniería Civil Informática | [Malla de la Facultad de Ingeniería](https://fi.udec.cl/pregrado/ingenieria-civil-informatica/malla/) · [PDF 2025](https://admision.udec.cl/wp-content/uploads/2025/09/Ing-Civil-Informatica.pdf) |
| USACH · Ingeniería Civil en Informática | [PDF oficial 2026](https://informatica.usach.cl/wp-content/uploads/2026/10/16113_ING-CIVIL-INFORMATICA-PLAN-COMUN_.pdf) |

## Atribución y derechos

Este catálogo se inspira en el trabajo de **Rodrigo Palacios (“Sbleit”)** en [Mallapp](https://mallapp.cl/), una aplicación chilena para explorar mallas universitarias. Su sitio fue estudiado como referencia de producto y de experiencia de uso.

- Sitio: <https://mallapp.cl/>
- Contacto del autor: <https://sbleit.net/>
- GitHub del autor: <https://github.com/SbleitZ>

Cómo citar la referencia de producto:

```text
Palacios, Rodrigo (“Sbleit”). Mallapp. https://mallapp.cl/ (consultado el 2026-11-30).
Contacto: https://sbleit.net/
```

**No se usaron los datos de Mallapp.** Su `robots.txt` deshabilita `/api/`, no se consumió ese endpoint y no se raspeó el sitio. Los datos de este repositorio son una compilación propia desde las fuentes oficiales que aparecen en `fuente.url` de cada malla. La atribución reconoce la referencia de producto, no una transferencia de datos ni de licencia.

Si eres autor de una malla o de una fuente y detectas un error, abre un issue con la URL oficial y la corrección.

## Licencias

- **Código** (scripts, HTML, CSS, JS): [MIT](LICENSE).
- **Datos** (JSON, CSV, XLSX y compilación): [CC BY 4.0](LICENSE-DATOS).
- **Publicación**: el catálogo se publica bajo esos mismos términos. Los derechos de cada plan de estudios siguen siendo de su universidad; la compilación, normalización y metadatos son del repositorio.

Al reutilizar los datos, cita:

```text
mallas-mimo (2026). Catálogo de mallas universitarias de Chile.
https://github.com/billibu-n/mallas-mimo · CC BY 4.0
```
