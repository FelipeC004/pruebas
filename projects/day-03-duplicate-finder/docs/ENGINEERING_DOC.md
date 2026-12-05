# Documento de Ingeniería — Day 03: Buscador de Archivos Duplicados

---

## 1. Problema y Objetivo

- **Problema:** Con el tiempo las carpetas locales acumulan copias exactas de archivos con nombres distintos (`foto.jpg`, `Copia de foto.jpg`, `backup/IMG_01.jpg`) ocupando espacio innecesario. Calcular el hash completo de todos los archivos del disco es lento e ineficiente, y borrar duplicados directamente conlleva alto riesgo de pérdida de datos si se elimina la copia incorrecta.
- **Objetivo:** Construir una herramienta CLI en TypeScript (Node.js) que recorre directorios de forma recursiva para detectar duplicados exactos por contenido mediante un **embudo de 3 fases** (tamaño → hash parcial → hash completo en streaming), elija de forma determinista qué copia conservar y permita mover duplicados a una **carpeta de cuarentena reversible (`--undo`)**.

---

## 2. Alcance y Requerimientos

### 2.1 Alcance (*Scope*)
- **Incluido (*In Scope*):**
  - Recorrido recursivo seguro omitiendo symlinks, archivos vacíos (`0 bytes`) y carpetas técnicas (`.git`, `node_modules`, `.venv`, `__pycache__`, `.duplicates_quarantine`).
  - Detección exacta de duplicados usando **embudo en 3 etapas**: agrupación por tamaño exacto → hash parcial de los primeros 8 KB → hash completo (`sha256` o `md5`) leído en bloques (*chunks* de 64 KB).
  - Modo solo reporte por defecto (nunca modifica archivos sin flag explícito) mostrando espacio recuperable y métricas de I/O ahorrado.
  - Política de retención determinista: por defecto conserva el archivo de **ruta relativa más corta**, desempatando por **orden alfabético de la ruta** (y soporta opcionalmente `oldest` / `newest`).
  - Borrado seguro mediante carpeta de cuarentena (`.duplicates_quarantine/`) replicando la ruta relativa original + manifiesto `manifest.json` y comando `--undo`.
- **Excluido (*Out of Scope*):**
  - Eliminación permanente directa (`unlink`) sin pasar por cuarentena.
  - Detección de "similares" (ej. fotos recomprimidas o videos con distinta calidad).
  - Interfaz gráfica (GUI).

### 2.2 Requerimientos Clave

| ID | Tipo | Descripción | Criterio de Verificación |
| :-: | :-: | :--- | :--- |
| `RF-01` | Funcional | Detectar copias exactas en subcarpetas aunque tengan nombres distintos. | `a.txt` y `sub/copia_distinta.txt` con contenido idéntico se agrupan bajo el mismo hash. |
| `RF-02` | Funcional | Aplicar embudo en 3 etapas (tamaño → primeros 8 KB → hash completo en streaming). | Archivos con tamaño único nunca se leen; archivos que difieren en el primer bloque no calculan hash completo. |
| `RF-03` | Funcional | Ignorar archivos de `0 bytes`, symlinks y carpetas técnicas por defecto. | Dos `.gitkeep` vacíos o copias dentro de `.git/` no se reportan como duplicados. |
| `RF-04` | Funcional | Seleccionar el archivo original a conservar usando **ruta más corta** y desempate **alfabético**. | Entre `b/copia.bin`, `a.bin` y `c.bin`, conserva `a.bin`. |
| `RF-05` | Funcional | Mover duplicados a `.duplicates_quarantine/` preservando ruta relativa y permitir `--undo`. | Tras `--quarantine`, solo queda el original; tras `--undo`, los duplicados vuelven a sus rutas exactas. |
| `RNF-01` | No Funcional | Lectura de archivos en *streaming* (`64 KB`) con cero dependencias externas en Node 24. | No carga archivos completos en RAM y corre con `node src/cli.ts` sin `npm install`. |

---

## 3. Diseño y Arquitectura

```text
cli.ts ──► scanner.ts    (Recorrido recursivo iterativo, filtros de seguridad y estadísticas)
       ──► hasher.ts     (Embudo en 3 fases: tamaño -> parcial 8KB -> SHA-256/MD5 en streams 64KB)
       ──► quarantine.ts (Selección determinista del original, cuarentena estructurada y --undo)
       ──► types.ts      (Contratos de tipos TypeScript)
```

---

## 4. Decisiones Técnicas Relevantes

### 4.1 TypeScript nativo en Node 24 sin dependencias externas
- **Decisión:** Escribir el proyecto en TypeScript usando exclusivamente módulos nativos de Node (`node:fs/promises`, `node:crypto`, `node:path`, `node:test`) aprovechando el soporte nativo de ejecución `.ts` de Node 24.
- **Trade-off:** Se evita `node_modules` y paso de compilación manual para una CLI pequeña, manteniendo tipado estricto verificable en el editor vía `tsconfig.json`.

### 4.2 Embudo de hashing en 3 etapas (Tamaño → 8 KB → Streaming 64 KB)
- **Decisión:** Nunca calcular el hash completo sin comprobar antes coincidencia exacta de `size` y de los primeros 8 KB.
- **Trade-off:** Agrega una pequeña complejidad en `hasher.ts`, pero reduce drásticamente el tiempo de escaneo y las lecturas de disco en carpetas con archivos grandes únicos.

### 4.3 Cuarentena local acumulativa con estructura relativa en vez de Papelera del SO
- **Decisión:** Mover duplicados a `.duplicates_quarantine/<ruta-relativa-original>` acumulando los registros en `manifest.json` entre ejecuciones, en lugar de depender de APIs nativas de la Papelera de Windows. Si una ruta relativa ya existía en cuarentena de un lote anterior, se renombra con ` (1)` para no sobrescribirla.
- **Trade-off:** Portable entre sistemas operativos, sin dependencias externas, sin pérdida de historial entre lotes y reversible con `--undo` (preservando en cuarentena cualquier archivo cuyo destino original esté ocupado). El espacio en disco se libera definitivamente cuando el usuario borra `.duplicates_quarantine/` manualmente.
