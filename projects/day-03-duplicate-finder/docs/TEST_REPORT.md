# Reporte de Pruebas y Cierre — Day 03: Buscador de Archivos Duplicados

---

## 1. Plan de Pruebas

- **Pruebas automatizadas:** Suite de 7 tests en `node:test` + `node:assert/strict` sobre directorios temporales aislados (`mkdtemp` / `rm`).
- **Prueba en vivo (*smoke test*):** Ejecución en modo solo lectura sobre el workspace `d:\Proyectos\30DAYS30PROJECTS`.
- **Entorno:** Windows / Node.js `v24.11.1` (TypeScript nativo, cero dependencias externas).
- **Comando de ejecución:**
  ```powershell
  cd projects/day-03-duplicate-finder
  npm test
  ```

---

## 2. Casos de Prueba y Resultados

| ID | Req. | Escenario | Resultado Esperado | Resultado Obtenido | Estado |
| :-: | :-: | :--- | :--- | :--- | :---: |
| `TC-01` | `RF-01` | Copias exactas con distinto nombre en subcarpetas anidadas | Agrupadas bajo un único hash; original conservado | 1 grupo detectado (`original.txt` vs `sub/deep/otro_nombre.txt`) | `PASS` |
| `TC-02` | `RF-02` | Embudo de 3 etapas (único 25 KB, diff temprano 8 KB, diff tardío byte 15.000, duplicado real 20 KB) | `7 escaneados -> 6 tamaño -> 4 parcial 8 KB -> 4 hash completo -> 1 grupo duplicado` | Métricas exactas y solo el par idéntico reportado | `PASS` |
| `TC-03` | `RF-03` | Exclusión de archivos vacíos (`0 B`) y carpetas `.git` / `node_modules` | 0 grupos reportados; 2 vacíos y 2 carpetas omitidas | Exclusiones exactas registradas en estadísticas | `PASS` |
| `TC-04` | `RF-04` | Política `shortest` + desempate alfabético (`a.bin`, `b.bin`, `c.bin`, `z/deep/copy.bin`) | Conserva `a.bin` y marca los otros 3 como duplicados | Orden determinista exacto verificado | `PASS` |
| `TC-05` | `RF-05` | Cuarentena preservando subcarpetas + `--undo` completo | Duplicado movido a `.duplicates_quarantine/backup/2026/doc.txt`; `--undo` lo restaura y elimina la cuarentena vacía | Restauración completa y limpieza automática verificadas | `PASS` |
| `TC-06` | `RF-05` | Cuarentena acumulativa en 2 lotes con misma subruta + `--undo` con conflicto | Ambos lotes acumulados en `manifest.json` (`totalMoved: 3`); `--undo` restaura 2 sin sobrescribir y conserva el conflicto en cuarentena | 0 sobrescrituras y manifiesto actualizado con el registro restante | `PASS` |
| `TC-07` | `RNF-01` | CLI solo reporte sin efectos secundarios + rechazo de algoritmo inválido | Exit code `0` sin tocar disco; `--algorithm sha999` retorna exit code `1` | Comportamiento CLI verificado | `PASS` |

- **Resumen automatizado:** `7 / 7 PASS` (`164 ms`).
- **Smoke test en vivo (`d:\Proyectos\30DAYS30PROJECTS`):** `42` archivos escaneados, `6` carpetas técnicas excluidas (`.git`, `.venv`, `__pycache__`), `0 B` leídos de contenido gracias al filtro de tamaño en Etapa 1.

---

## 3. Limitaciones Conocidas

1. **No distingue *hardlinks*:** Si dos rutas apuntan al mismo *inode* (hardlink), se reportan como duplicados de contenido aunque ya compartan bloques físicos en disco.
2. **Solo duplicados exactos bit a bit:** No detecta imágenes visualmente iguales con distinta compresión ni archivos con diferencias mínimas en metadatos.
3. **Liberación real de espacio manual:** `--quarantine` aísla los duplicados de forma segura pero mantiene los bytes en `.duplicates_quarantine/` hasta que el usuario elimine esa carpeta manualmente.

---

## 4. Conclusiones y Aprendizajes

- **El embudo por etapas marca la diferencia en disco real:** Comprobar primero tamaño exacto y luego 8 KB evitó leer un solo byte en el escaneo real del workspace, y el streaming en chunks de 64 KB mantiene constante el consumo de RAM.
- **TypeScript nativo en Node 24:** Permitió cambiar de stack (Python → TypeScript) con tipado estricto, `async/await` y `node:test` sin sumar `node_modules`.
- **Cuarentena acumulativa vs. destructiva:** Acumular registros en `manifest.json` y respetar conflictos al revertir evita perder archivos cuando el usuario ejecuta limpiezas en días distintos.
