# Seguimiento del Reto — 30 Days 30 Projects

Este documento es la fuente de verdad operativa del reto: registra el estado real de cada entrega, cambios de alcance o reprogramaciones, y las lecciones técnicas de cada jornada.

---

## Resumen Operativo

- **Completados:** `2 / 30` (`6.7%`)
- **En desarrollo:** `0`
- **Abandonados / Reprogramados:** `0`
- **Última actualización:** 2026-12-04

### Estados Válidos

| Estado | Significado Operativo | Regla de Uso |
| :--- | :--- | :--- |
| `⬜ Pendiente` | Día aún no iniciado. | Puede tener o no una idea tentativa asignada. |
| `🟨 En desarrollo` | Proyecto activo en diseño, código o pruebas. | Solo debería haber 1 proyecto en este estado a la vez. |
| `🟩 Completado` | Funcional, probado y con documentación proporcional cerrada. | Incluye enlace directo a su carpeta y entrada en la bitácora. |
| `🟥 Abandonado / Reprogramado` | Proyecto descartado, bloqueado o movido a otro día. | **Obligatorio** registrar la causa en la sección de *Incidencias y Reprogramaciones*. |

---

## Tablero de Proyectos (Días 01 al 30)

| Día | Estado | Proyecto | Categoría / Tipo | Stack Principal | Nivel | Fecha Cierre | Carpeta / Notas |
| :-: | :----: | :------- | :--------------- | :-------------- | :---: | :----------: | :-------------- |
| **01** | 🟩 Completado | Organizador automático de archivos | CLI / Automatización | Python 3 (Stdlib) | ★☆☆ | 2026-11-28 | [`day-01-file-organizer`](projects/day-01-file-organizer/) |
| **02** | 🟩 Completado | Renombrador masivo con Regex | CLI / Automatización | Python 3 + Pillow (EXIF) | ★☆☆ | 2026-12-04 | [`day-02-regex-renamer`](projects/day-02-regex-renamer/) |
| **03** | ⬜ Pendiente | *Por definir* | — | — | ★☆☆ | — | — |
| **04** | ⬜ Pendiente | *Por definir* | — | — | ★☆☆ | — | — |
| **05** | ⬜ Pendiente | *Por definir* | — | — | ★☆☆ | — | — |
| **06** | ⬜ Pendiente | *Por definir* | — | — | ★☆☆ | — | — |
| **07** | ⬜ Pendiente | *Por definir* | — | — | ★☆☆ | — | — |
| **08** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **09** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **10** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **11** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **12** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **13** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **14** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **15** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **16** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **17** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **18** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **19** | ⬜ Pendiente | *Por definir* | — | — | ★★☆ | — | — |
| **20** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |
| **21** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |
| **22** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |
| **23** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |
| **24** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |
| **25** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |
| **26** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |
| **27** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |
| **28** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |
| **29** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |
| **30** | ⬜ Pendiente | *Por definir* | — | — | ★★★ | — | — |

---

## Registro de Proyectos Abandonados o Reprogramados

Si un proyecto cambia de estado a `🟥 Abandonado / Reprogramado`, se registra aquí el motivo técnico o de alcance y qué se hizo en su lugar:

| Día | Proyecto Original | Motivo (Alcance / Bloqueo / Cambio de Idea) | Acción Tomada / Reprogramado a |
| :-: | :--- | :--- | :--- |
| — | *Sin incidencias registradas* | — | — |

---

## Distribución de Stacks y Categorías

| Categoría | Completados | Días |
| :--- | :---: | :--- |
| Frontend / UI & UX | 0 | — |
| Backend / APIs / Microservicios | 0 | — |
| CLI / Automatización / DevTools | 2 | Day 01 (Python Stdlib), Day 02 (Python + Pillow) |
| Datos / Algoritmos / Simulación | 0 | — |
| Full-Stack / Sistemas Integrados | 0 | — |

---

## Bitácora Diaria de Aprendizajes

Síntesis honesta al cerrar cada día (qué se construyó, qué decisión técnica valió la pena y qué limitación quedó abierta):

### Día 01 — [Organizador automático de archivos](projects/day-01-file-organizer/) (`2026-11-28`)
- **Lo construido:** CLI en Python sin dependencias que ordena directorios por categoría, extensión o fecha con modo `--dry-run`, resolución de colisiones (`archivo (1).ext`), exclusión de descargas activas (`.crdownload`, `.part`) y reversión completa (`--undo`).
- **Aprendizaje / Decisión clave:** Separar la planificación pura (`build_plan` con seguimiento en memoria de destinos reservados) de la ejecución física (`execute_plan`) garantiza que la simulación `--dry-run` prevea exactamente los mismos renombrados por colisión que ocurrirán en disco.
- **Limitación / Deuda consciente:** El manifiesto `.organizer_history.json` guarda solo el último lote ejecutado (un solo nivel de `--undo`).

### Día 02 — [Renombrador masivo con Regex](projects/day-02-regex-renamer/) (`2026-12-04`)
- **Lo construido:** CLI en Python + Pillow que renombra archivos en lote mediante Regex y prefijos de fecha (EXIF con respaldo a `mtime`), con rescate/bloqueo ante nombres vacíos, colisiones en 2 niveles (fecha -> contador), renombrado en 2 fases tolerante a fallos, `--dry-run` y `--undo`.
- **Aprendizaje / Decisión clave:** Planificación en 2 pasadas + ejecución en 2 fases temporales con rollback individual ante `PermissionError` para tolerar fallos en lotes grandes sin dejar archivos temporales sueltos. También diseñar tests sin falsos positivos (fechas EXIF vs `mtime` distintas y *mocking* de bloqueos).
- **Limitación / Deuda consciente:** Solo lee EXIF de imágenes (no metadatos internos de video/audio) y guarda un solo nivel de historial `--undo`.
