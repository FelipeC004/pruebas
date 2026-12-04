# Documento de Ingeniería — Day 02: Renombrador Masivo con Regex

---

## 1. Problema y Objetivo

- **Problema:** Al descargar series, capítulos, documentos o fotos de distintas fuentes, los nombres de archivo suelen venir llenos de etiquetas, códigos o formatos inconsistentes (ej. `[Subs]_Serie_01_[1080p].mkv` o `IMG_4821.JPG`). Renombrarlos a mano toma demasiado tiempo, y hacerlo con scripts improvisados con Regex conlleva riesgos altos: sobrescribir archivos que terminan con el mismo nombre, borrar el nombre completo por error o generar choques cuando un archivo adopta el nombre anterior de otro.
- **Objetivo:** Construir una herramienta CLI en Python que renombra archivos de una carpeta usando expresiones regulares y metadatos de fecha (EXIF con respaldo en fecha del archivo), con simulación previa (`--dry-run`), manejo seguro de colisiones y nombres vacíos, renombrado en dos fases y reversión (`--undo`).

---

## 2. Alcance y Requerimientos

### 2.1 Alcance (*Scope*)
- **Incluido (*In Scope*):**
  - Buscar y reemplazar mediante expresiones regulares (`re`) aplicado únicamente al nombre base (`stem`), conservando la extensión intacta.
  - Prefijo de fecha opcional (`--date-prefix`) leyendo primero metadatos EXIF reales (fotos) y cayendo a la fecha de modificación del archivo (`mtime`) si no existe EXIF.
  - Rescate automático si la Regex deja el nombre vacío usando metadatos de fecha; si no hay datos o el resultado tiene caracteres inválidos, el archivo se bloquea sin modificarse.
  - Resolución de colisiones en dos niveles: diferenciación por marca de fecha/hora y, si persiste el empate, sufijo incremental `(1)`, `(2)`.
  - Renombrado en dos fases con nombres temporales para evitar choques en cadena (ej. `ep1 -> ep2` y `ep2 -> ep3`).
  - Simulación previa (`--dry-run`) y reversión de la última ejecución (`--undo`).
- **Excluido (*Out of Scope*):**
  - Renombrado recursivo de subcarpetas.
  - Cambio de extensiones de archivo.
  - Interfaz gráfica (GUI).

### 2.2 Requerimientos Clave

| ID | Tipo | Descripción | Criterio de Verificación |
| :-: | :-: | :--- | :--- |
| `RF-01` | Funcional | Aplicar búsqueda/reemplazo Regex sobre el nombre base (`stem`) preservando la extensión. | `[Sub]_Cap_01.mkv` con patrón `^\[.*?\]_` -> `Cap_01.mkv`. |
| `RF-02` | Funcional | Agregar prefijo de fecha opcional usando EXIF (`DateTimeOriginal`) con fallback a `mtime`. | Foto con EXIF `2025:06:10` -> `2025-06-10_foto.jpg`; `.mkv` sin EXIF usa su `mtime`. |
| `RF-03` | Funcional | Si la Regex produce un nombre vacío, rescatarlo con fecha; si no hay fecha o hay caracteres ilegales, bloquear el archivo. | Nombre vacío con fecha -> `YYYY-MM-DD_HHMMSS.ext`; sin fecha o con `:`/`*` -> bloqueado. |
| `RF-04` | Funcional | Resolver colisiones diferenciando primero por fecha/hora y luego por contador `(1)`, `(2)`. | Dos archivos que convergen a `Cap01.mkv` no se sobrescriben y reciben sufijo único. |
| `RF-05` | Funcional | Ejecutar renombrados en 2 fases temporales para soportar desplazamientos/intercambios sin colisión. | `ep1.mkv -> ep2.mkv` y `ep2.mkv -> ep3.mkv` en el mismo lote funciona sin error. |
| `RF-06` | Funcional | Soportar modo `--dry-run` sin tocar disco y `--undo` para restaurar nombres originales. | `--dry-run` no altera archivos; `--undo` revierte exactamente el último lote. |
| `RNF-01` | No Funcional | Dependencias aisladas en `requirements.txt` (`Pillow`) con degradación controlada si falta EXIF. | Archivos no-imagen nunca lanzan errores no controlados al intentar leer EXIF. |

---

## 3. Diseño y Arquitectura

Separación en 5 módulos con responsabilidades acotadas:

```text
cli.py ──► renamer.py ──► metadata.py    (Lee EXIF vía Pillow + fallback a mtime)
               │      └──► transformer.py (Lógica pura: Regex, prefijo, rescate de vacío, validación)
               └──► models.py             (Dataclasses de acciones, bloqueos, plan y undo)
```

- **`models.py`:** Define los contratos de datos (`FileTimestamp`, `RenameAction`, `SkippedFile`, `RenamePlan`, `UndoResult`).
- **`metadata.py`:** Aísla por completo la dependencia con `Pillow`. Expone una función simple que devuelve un `FileTimestamp` indicando tanto la fecha como su origen (`"exif"`, `"mtime"` o `"none"`).
- **`transformer.py`:** Módulo 100% puro (no escribe ni lee disco). Compila la Regex, transforma el nombre base, aplica prefijo de fecha si corresponde, ejecuta la lógica de rescate ante nombres vacíos y valida caracteres prohibidos del sistema operativo.
- **`renamer.py`:** Escanea el directorio, coordina `metadata` y `transformer`, resuelve colisiones, ejecuta el renombrado en 2 fases temporales y administra `.renamer_history.json` para `--undo`.
- **`cli.py`:** Parsea argumentos y muestra el reporte claro de *Antes -> Después*, colisiones y archivos bloqueados.

---

## 4. Decisiones Técnicas Relevantes

### 4.1 Lectura de EXIF con `Pillow` y degradación a `mtime`
- **Decisión:** Incorporar `Pillow` exclusivamente en `metadata.py` para leer etiquetas EXIF (`DateTimeOriginal`, `DateTimeDigitized`, `DateTime`) y caer automáticamente a la fecha de modificación del archivo si el formato no soporta EXIF o la metadata está ausente/corrupta.
- **Trade-off:** Suma una dependencia externa al proyecto, pero evita depender de fechas alteradas al copiar o descargar fotos sin romper el flujo para videos, documentos o archivos sin metadatos.

### 4.2 Rescate de nombres vacíos y bloqueo seguro
- **Decisión:** Cuando una Regex borra todo el nombre del archivo, intentar rescatarlo con la fecha obtenida (`YYYY-MM-DD_HHMMSS`). Si no hay metadato utilizable o el nombre resultante viola reglas del sistema de archivos (ej. `<>:"/\|?*` o nombres reservados de Windows), el archivo queda bloqueado y no se renombra.
- **Trade-off:** Evita fallos del sistema operativo y protege al usuario frente a Regex demasiado agresivas sin abortar necesariamente archivos válidos.

### 4.3 Colisiones en dos niveles (fecha/hora -> contador incremental)
- **Decisión:** Ante una colisión en el destino, diferenciar primero usando la fecha/hora del archivo (`_YYYYMMDD_HHMMSS`). Solo si persiste el empate (dos archivos con el mismo segundo), agregar ` (1)`, ` (2)`.
- **Trade-off:** Produce nombres más informativos y ordenables cronológicamente que un número arbitrario, manteniendo garantía matemática de no sobrescritura.

### 4.4 Renombrado físico en 2 fases con nombres temporales
- **Decisión:** Al aplicar cambios reales, primero renombrar cada archivo involucrado a un identificador temporal único (`__renamer_tmp_<uuid>__`) y en la segunda fase mover cada temporal a su destino final.
- **Trade-off:** Duplica las llamadas a `rename()` sobre el sistema de archivos (costo despreciable en carpetas locales), pero elimina por completo los choques en cadena (`a -> b`, `b -> c` o `a <-> b`).
