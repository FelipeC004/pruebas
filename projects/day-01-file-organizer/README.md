# Day 01 — Organizador Automático de Archivos (`file-organizer`)

> **Resumen en una línea:** Herramienta CLI en Python (sin dependencias externas) para organizar carpetas caóticas como `Descargas` por **categoría**, **extensión** o **fecha**, con **modo de simulación (`--dry-run`)**, prevención de sobrescritura y **reversión (`--undo`)**.

- **Día:** `01 / 30`
- **Categoría:** `CLI / Automatización`
- **Nivel de Complejidad:** `★☆☆ Básico`
- **Estado:** `🟩 Completado`

---

## Stack Tecnológico

- **Lenguaje:** Python 3.11+ (`pathlib`, `shutil`, `argparse`, `dataclasses`, `json`, `datetime`)
- **Dependencias Externas:** Ninguna (*Zero-dependency*, 100% librería estándar)
- **Pruebas:** `unittest` (Librería estándar de Python)

---

## Características Principales

1. **Tres Estrategias de Organización (`--mode`):**
   - `category` *(por defecto)*: Agrupa en carpetas semánticas (`Images`, `Documents`, `Audio`, `Video`, `Archives`, `Code`, `Executables`, `Data`, `Others`).
   - `extension`: Agrupa en subcarpetas según la extensión normalizada (`pdf/`, `jpg/`, `no-extension/`).
   - `date`: Agrupa cronológicamente según la fecha de última modificación del archivo (`YYYY-MM/` o `YYYY-MM-DD/`).
2. **Modo de Simulación Seguro (`--dry-run`):** Calcula y muestra en consola el plan exacto de movimientos, colisiones resueltas y resumen por carpeta destino **sin tocar el disco**.
3. **Cero Pérdida de Datos (Resolución de Colisiones):** Si en la carpeta destino ya existe `factura.pdf`, renombra automáticamente el archivo entrante a `factura (1).pdf`, `factura (2).pdf`, etc.
4. **Protección de Archivos Sensibles:** Ignora automáticamente archivos ocultos (`.DS_Store`, `.gitignore`), el propio historial de movimientos y descargas en curso (`.crdownload`, `.part`, `.tmp`).
5. **Reversión Completa (`--undo`):** Cada ejecución real guarda un manifiesto `.organizer_history.json` que permite restaurar los archivos a su ubicación original con un solo comando.

---

## Instalación y Uso Rápido

### Prerrequisitos
- Python `>= 3.10` (probado en Python `3.13.2`). No requiere `pip install`.

### Comandos Principales

```bash
# Posicionarse en la carpeta del proyecto
cd projects/day-01-file-organizer

# 1. Simular organización por categoría (NO mueve archivos)
python -m src.cli /ruta/a/Descargas --mode category --dry-run

# 2. Organizar realmente por categoría
python -m src.cli /ruta/a/Descargas --mode category

# 3. Simular organización por fecha (formato YYYY-MM)
python -m src.cli /ruta/a/Descargas --mode date --dry-run

# 4. Organizar por extensión
python -m src.cli /ruta/a/Descargas --mode extension

# 5. Revertir la última organización realizada en esa carpeta
python -m src.cli /ruta/a/Descargas --undo

# 6. Ejecutar la suite de pruebas automatizadas
python -m unittest discover -s tests -v
```

---

## Estructura del Proyecto

```text
day-01-file-organizer/
├── README.md                   # Guía rápida y referencia de comandos
├── docs/
│   ├── ENGINEERING_DOC.md      # Especificación, arquitectura y decisiones técnicas
│   └── TEST_REPORT.md          # Casos de prueba ejecutados, resultados y conclusiones
├── src/
│   ├── __init__.py
│   ├── models.py               # Modelos de datos inmutables (FileMove, ExecutionReport)
│   ├── strategies.py           # Reglas de clasificación (categoría, extensión, fecha)
│   ├── organizer.py            # Motor de planificación, resolución de colisiones, ejecución y undo
│   └── cli.py                  # Interfaz de línea de comandos y formateo de salida
└── tests/
    └── test_organizer.py       # Suite de pruebas unitarias y de integración en disco temporal
```

---

## Documentación de Ingeniería

- **[Documento de Ingeniería (`docs/ENGINEERING_DOC.md`)](docs/ENGINEERING_DOC.md)**
- **[Reporte de Pruebas y Cierre (`docs/TEST_REPORT.md`)](docs/TEST_REPORT.md)**
