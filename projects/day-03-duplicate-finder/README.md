# Day 03 — Buscador de Archivos Duplicados (`duplicate-finder`)

Herramienta CLI en **TypeScript (Node.js 24, cero dependencias externas)** que recorre directorios recursivamente para detectar copias exactas por contenido (`SHA-256` o `MD5`) usando un embudo de 3 fases, y permite aislar duplicados en una carpeta de cuarentena acumulativa con reversión (`--undo`).

- **Día:** `03 / 30`
- **Categoría:** `CLI / Automatización`
- **Stack:** TypeScript + Node.js 24 (`node:fs/promises`, `node:crypto`, `node:util`, `node:test`)

## Qué hace

- **Embudo de 3 etapas para máximo rendimiento:**
  1. Agrupa por tamaño exacto (`0` bytes leídos para archivos únicos).
  2. Calcula hash parcial de los primeros `8 KB` solo para archivos que empatan en tamaño.
  3. Calcula `SHA-256` (o `MD5`) completo en streaming de `64 KB` solo para los sobrevivientes (y reutiliza el hash parcial si el archivo pesa `<= 8 KB`).
- **Recorrido recursivo seguro:** Ignora archivos de `0 bytes`, enlaces simbólicos (*symlinks*) y carpetas técnicas (`.git`, `node_modules`, `.venv`, `__pycache__`, `.duplicates_quarantine`).
- **Política de retención determinista:** Por defecto conserva la copia con la **ruta relativa más corta**, desempatando por **orden alfabético** (`--keep shortest | oldest | newest`).
- **Cuarentena segura y acumulativa (`--quarantine` + `--undo`):** Mueve los duplicados a `.duplicates_quarantine/` replicando su estructura de subcarpetas y acumulando registros en `manifest.json` para poder restaurar todo con `--undo`.

## Requisitos y Comandos

Requiere **Node.js `>= 22.18`** (probado en `v24.11.1`). No requiere `npm install`.

```powershell
cd projects/day-03-duplicate-finder

# 1. Solo escanear y reportar duplicados (NO modifica ningún archivo)
node src/cli.ts C:\ruta\a\carpeta

# 2. Usar MD5 o cambiar política de retención
node src/cli.ts C:\ruta\a\carpeta --algorithm md5 --keep oldest

# 3. Mover duplicados a .duplicates_quarantine/ (acumulativo)
node src/cli.ts C:\ruta\a\carpeta --quarantine

# 4. Restaurar todos los archivos desde la cuarentena
node src/cli.ts C:\ruta\a\carpeta --undo

# 5. Ejecutar suite de pruebas automatizadas
npm test
```

## Documentación

- [Documento de Ingeniería (`docs/ENGINEERING_DOC.md`)](docs/ENGINEERING_DOC.md)
- [Reporte de Pruebas (`docs/TEST_REPORT.md`)](docs/TEST_REPORT.md)
