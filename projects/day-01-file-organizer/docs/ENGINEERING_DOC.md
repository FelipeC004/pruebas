# Documento de Ingeniería — Day 01: Organizador Automático de Archivos

---

## 1. Problema y Objetivo

- **Problema:** Las carpetas de uso frecuente como `Descargas` acumulan cientos de archivos heterogéneos (instaladores, PDFs, imágenes, comprimidos). Organizarlos manualmente es tedioso, pero ejecutar scripts simples de movimiento automático suele ser riesgoso: pueden sobrescribir archivos con el mismo nombre, mover descargas que aún no terminaron o aplicar una clasificación no deseada sin posibilidad de previsualizar ni volver atrás.
- **Objetivo:** Construir una herramienta CLI en Python que clasifique y ordene los archivos de un directorio por **categoría**, **extensión** o **fecha**, separando estrictamente la **planificación (simulación `--dry-run`)** de la **ejecución en disco**, garantizando cero sobrescrituras y permitiendo revertir la última operación (`--undo`).

---

## 2. Alcance y Requerimientos

### 2.1 Alcance (*Scope*)
- **Incluido (*In Scope*):**
  - Clasificación de archivos de primer nivel del directorio objetivo por **categoría**, **extensión** o **fecha de modificación** (`YYYY-MM` o `YYYY-MM-DD`).
  - Modo de simulación (`--dry-run`) que muestra el plan exacto de movimientos y estadísticas sin alterar el sistema de archivos.
  - Resolución determinista de colisiones de nombres (`archivo (1).ext`) tanto en ejecución real como durante la simulación.
  - Exclusión automática de subdirectorios existentes, archivos ocultos (prefijo `.`) y descargas activas/incompletas (`.crdownload`, `.part`, `.tmp`, `.download`).
  - Registro de la última ejecución real en un manifiesto JSON local y comando `--undo` para restaurar los archivos.
- **Excluido (*Out of Scope*):**
  - Escaneo recursivo profundo de subcarpetas (para evitar desarmar carpetas o proyectos ya estructurados dentro de `Descargas`).
  - Monitoreo en tiempo real como demonio en segundo plano (*filesystem watcher*).
  - Interfaz gráfica (GUI).

### 2.2 Requerimientos Funcionales (RF) y No Funcionales (RNF)

| ID | Tipo | Descripción | Criterio de Verificación |
| :-: | :-: | :--- | :--- |
| `RF-01` | Funcional | Clasificar archivos por **categoría** semántica (`Images`, `Documents`, `Audio`, `Video`, `Archives`, `Code`, `Executables`, `Data`, `Others`). | Archivos `.pdf`, `.jpg`, `.zip`, etc. se asignan a su carpeta de categoría correspondiente. |
| `RF-02` | Funcional | Clasificar archivos por **extensión** normalizada en minúsculas (o `no-extension` si carece de ella). | `FOTO.JPG` -> `jpg/FOTO.JPG`; `README` -> `no-extension/README`. |
| `RF-03` | Funcional | Clasificar archivos por **fecha de modificación** (`YYYY-MM` por defecto, o `YYYY-MM-DD` con flag). | Un archivo modificado en noviembre 2026 se asigna a `2026-11/`. |
| `RF-04` | Funcional | Soportar **modo simulación (`--dry-run`)** sin efectos secundarios en disco. | Tras correr con `--dry-run`, el directorio objetivo permanece idéntico bit a bit. |
| `RF-05` | Funcional | Evitar sobrescrituras renombrando archivos en colisión con sufijo incremental ` (N)`. | Si `doc.pdf` ya existe en destino (o dos archivos colisionan en el mismo lote), el segundo pasa a `doc (1).pdf`. |
| `RF-06` | Funcional | Ignorar archivos ocultos y descargas en tránsito (`.crdownload`, `.part`, `.tmp`). | Dichos archivos aparecen como omitidos (*skipped*) y permanecen en la raíz. |
| `RF-07` | Funcional | Permitir **revertir (`--undo`)** la última organización ejecutada mediante un manifiesto local. | Al ejecutar `--undo`, los archivos movidos vuelven a su ruta original y se limpia el manifiesto. |
| `RNF-01` | No Funcional | **Cero dependencias externas:** Ejecutable con cualquier instalación estándar de Python 3.10+. | No requiere entorno virtual ni instalación de paquetes de terceros. |

---

## 3. Diseño y Arquitectura

El diseño separa la lógica en **cuatro módulos pequeños** bajo un pipeline de dos fases (**Planificación pura** -> **Ejecución de I/O**):

```text
[CLI (cli.py)]
      │  Parsea argumentos y valida ruta
      ▼
[Planner / Organizer (organizer.py)] ──► [Strategies (strategies.py)]
      │                                  Calcula subcarpeta destino (category | extension | date)
      ├─ Fase 1: build_plan() (Pura lectura, resuelve colisiones virtuales, 0 escrituras)
      │          Retorna ExecutionPlan con lista de FileMove y archivos omitidos
      │
      └─ Fase 2: execute_plan() (Solo si dry_run=False)
                 Crea carpetas, mueve archivos y escribe .organizer_history.json
```

- **`src/models.py`**: Define estructuras inmutables (`FileMove`, `SkippedFile`, `ExecutionPlan`, `UndoResult`) usando `dataclasses`.
- **`src/strategies.py`**: Contiene el mapa de categorías por extensión y las funciones puras que, dado un `Path` y un modo (`category`, `extension`, `date`), devuelven el nombre de la carpeta destino.
- **`src/organizer.py`**:
  - `build_plan()`: Escanea el primer nivel del directorio, filtra archivos protegidos/ocultos y calcula la ruta destino final resolviendo colisiones tanto contra archivos que ya existen en disco como contra archivos del mismo lote que van hacia la misma carpeta.
  - `execute_plan()`: Ejecuta físicamente los movimientos de un `ExecutionPlan` y persiste `.organizer_history.json`.
  - `undo_last_run()`: Lee `.organizer_history.json`, revierte los movimientos en orden inverso y elimina las carpetas destino que hayan quedado vacías.
- **`src/cli.py`**: Interfaz `argparse` que formatea la tabla de movimientos planeados/ejecutados y el resumen estadístico.

*(No se incluye diagrama UML de clases adicional porque las 4 estructuras de datos son `dataclasses` planas sin jerarquía de herencia).*

---

## 4. Decisiones Técnicas Relevantes

### 4.1 Separación entre Planificación (`build_plan`) y Ejecución (`execute_plan`) con estado virtual de colisiones
- **Decisión:** En lugar de comprobar si el archivo destino existe justo en el momento de llamar a `shutil.move()`, el planificador mantiene un conjunto en memoria (`reserved_destinations`) con las rutas que ya existen en disco más las rutas que van siendo asignadas en el lote actual.
- **Motivo / Trade-off:** Esto garantiza que la salida de `--dry-run` sea **100% fiel** a lo que ocurrirá en la ejecución real (por ejemplo, si el plan mueve una carpeta o si ya existe `Documents/nota.txt`, el `--dry-run` informará que `./nota.txt` se moverá como `Documents/nota (1).txt`). Además, hace que toda la lógica de negocio sea testeable sin necesidad de mover archivos reales en cada test unitario.

### 4.2 No recursividad por defecto (Solo nivel raíz del directorio objetivo)
- **Decisión:** El organizador solo procesa archivos ubicados directamente en la raíz del directorio indicado e ignora subdirectorios.
- **Motivo / Trade-off:** En una carpeta `Descargas` real suele haber carpetas descomprimidas con proyectos o aplicaciones portables. Si el organizador fuera recursivo, destruiría la estructura interna de esas subcarpetas moviendo sus `.dll`, `.py` o `.png` a las carpetas globales.

### 4.3 Manifiesto de reversión local (`.organizer_history.json`)
- **Decisión:** Guardar un archivo oculto `.organizer_history.json` dentro de la carpeta organizada con la lista de pares `{source, destination}` de la última ejecución real.
- **Motivo / Trade-off:** Cualquier herramienta que mueve archivos masivamente puede aplicarse por error con el modo equivocado (ej. ordenar por `extension` cuando el usuario quería `category`). Un manifiesto JSON ligero permite revertir la operación en 1 segundo con `--undo` y limpia automáticamente las subcarpetas vacías tras restaurar los archivos.
