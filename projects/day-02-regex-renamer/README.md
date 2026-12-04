# Day 02 — Renombrador Masivo con Regex (`regex-renamer`)

Herramienta CLI en Python para limpiar y renombrar archivos en lote usando expresiones regulares y metadatos de fecha (EXIF en fotos con respaldo en fecha del sistema), con simulación previa (`--dry-run`), tolerancia a fallos en 2 fases y reversión (`--undo`).

- **Día:** `02 / 30`
- **Categoría:** `CLI / Automatización`
- **Stack:** Python 3 + `Pillow` (aislado en `.venv`)

## Qué hace

- Aplica búsqueda y reemplazo Regex solo al **nombre base** (`stem`), sin tocar la extensión.
- Agrega prefijo de fecha opcional (`--date-prefix`) leyendo primero **EXIF (`DateTimeOriginal`)** y cayendo a la fecha de modificación (`mtime`) si el archivo no tiene EXIF.
- Si una Regex borra todo el nombre, lo rescata usando la fecha disponible; si no hay datos o el resultado tiene caracteres inválidos en Windows, bloquea ese archivo sin tocarlo.
- Resuelve colisiones en 2 niveles: primero diferencia por fecha/hora (`_YYYYMMDD_HHMMSS`) y, si persiste el empate, agrega `(1)`, `(2)`.
- Renombra en **2 fases con nombres temporales** y tolerancia a fallos por archivo (evita choques en cadena como `00ep -> 0ep -> ep` y nunca deja archivos temporales tirados si uno está abierto).
- Permite simular sin riesgo (`--dry-run`) y deshacer el último lote (`--undo`).

## Instalación (entorno aislado del Día 02)

```powershell
cd projects/day-02-regex-renamer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ejemplos de uso

```powershell
# 1. Simular limpieza de etiquetas tipo "[Fansub]_" en capítulos
python -m src.cli C:\ruta\carpeta -p "^\[.*?\]_" -r "" --dry-run

# 2. Reformatear usando grupos de captura (\1, \2)
python -m src.cli C:\ruta\carpeta -p "^\[.*?\]_(.+?)_(\d+)_\[.*?\]$" -r "\1 - E\2" --dry-run

# 3. Agregar prefijo de fecha (EXIF si es foto, mtime si no)
python -m src.cli C:\ruta\fotos --date-prefix --dry-run

# 4. Aplicar cambios reales (quitar --dry-run) y deshacer si hace falta
python -m src.cli C:\ruta\carpeta -p "^\[.*?\]_" -r ""
python -m src.cli C:\ruta\carpeta --undo

# 5. Correr pruebas automatizadas
python -m unittest discover -s tests -v
```

## Documentación

- [Documento de Ingeniería (`docs/ENGINEERING_DOC.md`)](docs/ENGINEERING_DOC.md)
- [Reporte de Pruebas (`docs/TEST_REPORT.md`)](docs/TEST_REPORT.md)
