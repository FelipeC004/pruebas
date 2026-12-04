# Reporte de Pruebas y Cierre — Day 02: Renombrador Masivo con Regex

---

## 1. Plan de Pruebas

- **Tipo de pruebas:** Unitarias y de integración sobre directorios temporales aislados (`unittest` + `tempfile.TemporaryDirectory`), imágenes JPEG sintéticas con EXIF real (`Pillow`) y simulación de bloqueo de archivo en Windows (`unittest.mock.patch` lanzando `PermissionError`).
- **Entorno:** Windows / Python `3.13.2` + `Pillow 13.0.0` (entorno virtual aislado `.venv`).
- **Comando de ejecución:**
  ```powershell
  cd projects/day-02-regex-renamer
  .\.venv\Scripts\python.exe -m unittest discover -s tests -v
  ```

---

## 2. Casos de Prueba y Resultados

| ID | Req. | Escenario | Resultado Esperado | Resultado Obtenido | Estado |
| :-: | :-: | :--- | :--- | :--- | :---: |
| `TC-01` | `RF-01` | Limpieza Regex con grupos de captura (`\1`, `\2`) | `[Fansub]_One_Piece_042_[1080p].mkv` -> `One_Piece - E042.mkv` preservando `.mkv` | Renombrado exacto, extensión intacta | `PASS` |
| `TC-02` | `RF-02` | Prefijo de fecha EXIF real (`2024`) vs `mtime` (`2026`) | Foto `.jpg` usa EXIF (`2024-07-19_`); `.mkv` cae a `mtime` (`2026-12-01_`) | Ambos prefijos exactos y `date_source` correcto (`exif` / `mtime`) | `PASS` |
| `TC-03` | `RF-03` | Rescate de nombre vacío con metadato + `--date-prefix` | Nombre borrado por Regex se rescata como `2025-03-08_091530.jpg` sin duplicar prefijo | Rescatado con fecha EXIF sin duplicación | `PASS` |
| `TC-04` | `RF-03` | Bloqueo ante nombre vacío sin metadato, caracteres ilegales o reservado Windows (`CON`) | `TransformResult.is_blocked == True` | Los 3 casos bloqueados de forma segura | `PASS` |
| `TC-05` | `RF-04` | Colisión en 2 niveles (fecha/hora -> contador `(1)`) | 3 archivos que convergen a `Cap01.mkv`: 1 directo, 1 por timestamp, 1 por contador `(1)` | Los 3 preservados con contenido intacto | `PASS` |
| `TC-06` | `RF-05` / `RF-06` | Desplazamiento en cadena en 2 fases (`00ep -> 0ep -> ep`) y `--undo` | Renombrado sin colisión falsa y reversión exacta a nombres originales | Ambos archivos renombrados y luego restaurados intactos | `PASS` |
| `TC-07` | `RF-05` | Tolerancia a fallos: archivo bloqueado en Fase 1 (`PermissionError`) | Archivo independiente se renombra; bloqueado falla en Fase 1; dependiente se revierte en Fase 2 sin dejar `__renamer_tmp_*` | `ok.txt` completado, `0ep.mkv` falló en Fase 1, `00ep.mkv` revertido, 0 temporales sueltos | `PASS` |
| `TC-08` | `RF-06` | `--dry-run` y códigos de salida CLI | `--dry-run` no toca disco (`exit 0`); Regex inválida retorna `exit 1` con mensaje en `stderr` | Códigos `0` y `1` verificados | `PASS` |

- **Resumen:** `8 / 8 PASS` en `0.167s`.

---

## 3. Limitaciones Conocidas

1. **Un solo nivel de historial (`--undo`):** `.renamer_history.json` almacena solo la última ejecución real.
2. **Solo metadatos EXIF de imágenes:** No extrae fechas internas de contenedores de video (`.mp4`/`.mkv`) ni tags ID3 de audio (usa `mtime` del sistema de archivos para esos formatos).
3. **Renombrado solo en primer nivel:** No recorre subcarpetas de forma recursiva por diseño.

---

## 4. Conclusiones y Aprendizajes

- **Planificación en 2 pasadas:** Separar qué archivos se quedan quietos de cuáles cambian de nombre permite resolver corrimientos en cadena (`00ep -> 0ep -> ep`) sin disparar falsas colisiones.
- **Tolerancia a fallos + rollback individual:** Omitir archivos bloqueados en Fase 1 y revertir solo el archivo afectado en Fase 2 evita abortar lotes grandes sin dejar nunca nombres temporales abandonados.
- **Diseño de tests que no mienten:** Forzar fechas distintas entre EXIF (`2024`) y `mtime` (`2026`), y usar *mocking* para simular `PermissionError`, evita falsos positivos y valida el comportamiento real ante fallos.
