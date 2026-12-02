# Reporte de Pruebas, Validación y Cierre — Day 01: Organizador Automático de Archivos

---

## 1. Plan de Pruebas

- **Tipo de pruebas aplicadas:** Pruebas unitarias y de integración sobre sistema de archivos real usando `tempfile.TemporaryDirectory` (`unittest`).
- **Entorno de ejecución:** Windows / Python `3.13.2`.
- **Comando para reproducir las pruebas:**
  ```bash
  cd projects/day-01-file-organizer
  python -m unittest discover -s tests -v
  ```

---

## 2. Casos de Prueba y Resultados de Validación

| ID Caso | Req. Asociado | Escenario / Descripción | Datos de Entrada | Resultado Esperado | Resultado Obtenido | Estado |
| :---: | :---: | :--- | :--- | :--- | :--- | :---: |
| `TC-01` | `RF-01` | Clasificación por **categoría** semántica | `photo.JPG`, `report.pdf`, `song.mp3`, `backup.zip`, `unknown.xyz` | Archivos movidos a `Images/`, `Documents/`, `Audio/`, `Archives/`, `Others/` + manifiesto JSON creado | Todos los archivos en sus carpetas esperadas y `.organizer_history.json` generado | `PASS` |
| `TC-02` | `RF-02` | Clasificación por **extensión** normalizada y sin extensión | `Invoice.PDF`, `README` | Movidos a `pdf/Invoice.PDF` y `no-extension/README` | Rutas creadas en minúsculas y archivo sin extensión agrupado en `no-extension/` | `PASS` |
| `TC-03` | `RF-03` | Clasificación por **fecha de modificación** (`YYYY-MM`) | Archivos con `mtime` en `2026-10` y `2026-11` | Agrupados en `2026-10/` y `2026-11/` | Carpetas cronológicas exactas según timestamp | `PASS` |
| `TC-04` | `RF-04` | Seguridad del **modo simulación (`--dry-run`)** | `contract.pdf`, `avatar.png` con `dry_run=True` | Reporta 2 movimientos planeados sin crear carpetas ni mover archivos | 0 cambios en el directorio temporal; reporte de simulación exacto | `PASS` |
| `TC-05` | `RF-05` | Prevención de sobrescritura ante **colisiones múltiples** | `Documents/invoice.pdf` y `Documents/invoice (1).pdf` ya existentes + nuevo `invoice.pdf` | Nuevo archivo renombrado a `Documents/invoice (2).pdf` preservando contenido de los 3 | Los 3 archivos conservan su contenido intacto (`existing-v1`, `v2`, `incoming-v3`) | `PASS` |
| `TC-06` | `RF-06` | Filtro de **archivos ocultos y descargas en curso** | `.DS_Store`, `ubuntu.iso.crdownload`, `video.mp4.part`, `clean.pdf` | Solo mueve `clean.pdf`; los otros 3 quedan en raíz como `skipped` | 1 movido, 3 omitidos con razón explícita en el reporte | `PASS` |
| `TC-07` | `RF-07` | **Reversión (`--undo`)** y limpieza de carpetas vacías | Directorio previamente organizado con 2 archivos | Archivos vuelven a la raíz, carpetas `Documents/` e `Images/` vacías se eliminan | 2 archivos restaurados, subcarpetas vacías y `.organizer_history.json` eliminados | `PASS` |
| `TC-08` | `RNF-01` | Ejecución por CLI y códigos de salida (`0` éxito, `1` error) | Llamada a `main()` con ruta válida en `--dry-run` y con ruta inexistente | Exit code `0` en simulación válida y `1` con mensaje en `stderr` si la ruta no existe | Códigos de retorno `0` y `1` verificados | `PASS` |

### Resumen de Ejecución
- **Total de casos automatizados:** `8`
- **Exitosos (`PASS`):** `8` (`0.117s`)
- **Fallidos (`FAIL`):** `0`

---

## 3. Limitaciones Conocidas

1. **Un solo nivel de historial (`--undo`):** El archivo `.organizer_history.json` almacena únicamente la última ejecución real sobre ese directorio (una segunda ejecución real sobrescribe el historial anterior).
2. **Clasificación basada en extensión, no en *magic bytes*:** Si un archivo PDF fue guardado sin extensión o con extensión errónea (`.tmp`), no se inspecciona su cabecera binaria.
3. **Colisiones por mayúsculas/minúsculas en el mismo lote en Windows:** Al usar `Path` nativo en Windows (sistema *case-insensitive*), `Foto.jpg` y `foto.jpg` no pueden coexistir en la misma carpeta origen, pero si vinieran de flujos distintos el comparador de `reserved_paths` depende de la igualdad de `Path` del sistema operativo.

---

## 4. Conclusiones y Aprendizajes

- **Separar planificación de efectos secundarios simplifica todo:** Hacer que `build_plan()` sea 100% libre de escrituras en disco permitió que el modo `--dry-run` no fuera un `if` disperso por todo el código, sino simplemente omitir la llamada a `execute_plan()`.
- **Proteger casos reales de una carpeta `Descargas`:** Ignorar extensiones parciales (`.crdownload`, `.part`) y no entrar recursivamente en subcarpetas evita los dos errores más destructivos de los scripts caseros para ordenar descargas.
