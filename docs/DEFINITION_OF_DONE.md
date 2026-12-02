# Definition of Done (DoD) — Criterio Pragmático de Cierre

Antes de marcar un proyecto como `🟩 Completado` en [`PROGRESS.md`](../PROGRESS.md), verifica estos puntos con **criterio de ingeniería proporcional** (sin llenar casillas por compromiso):

---

## 1. Diseño y Documentación (`docs/ENGINEERING_DOC.md`)

- [ ] **Problema y Alcance claros:** Queda claro qué resuelve el proyecto y qué se dejó fuera (*Out of Scope*) para cerrarlo en un día.
- [ ] **Requerimientos verificables:** Los requerimientos funcionales clave están definidos de forma que puedan probarse.
- [ ] **Arquitectura concisa:** Se entiende cómo se divide el código (módulos/responsabilidades).
- [ ] **Cero relleno documental:**
  - Solo se incluyeron diagramas UML si realmente ayudan a entender el diseño.
  - Solo se documentaron decisiones técnicas no triviales (con *trade-offs* reales) dentro del documento del proyecto.

## 2. Código e Ingeniería (`src/`)

- [ ] **Funcionalidad cumplida:** El proyecto resuelve el problema planteado y se ejecuta sin errores.
- [ ] **Modularidad y manejo de errores:** Responsabilidades separadas y entradas inválidas o casos borde manejados con seguridad.
- [ ] **Código revisado:** Todo código generado con apoyo de IA fue leído, comprendido y depurado de artefactos innecesarios.
- [ ] **Repositorio limpio:** Sin secretos, entornos virtuales, `node_modules` ni binarios temporales.

## 3. Validación y Cierre (`tests/`, `docs/TEST_REPORT.md` y `PROGRESS.md`)

- [ ] **Pruebas reales ejecutadas:** Se validaron el camino feliz y los casos borde críticos (preferiblemente con pruebas automatizadas).
- [ ] **Reporte honesto:** `docs/TEST_REPORT.md` refleja resultados reales, limitaciones conocidas y conclusiones genuinas.
- [ ] **README reproducible:** `README.md` del proyecto permite ejecutarlo y probarlo en menos de 1 minuto.
- [ ] **Progreso actualizado:** Estado actualizado en [`PROGRESS.md`](../PROGRESS.md) (`🟩 Completado`, o `🟥 Abandonado / Reprogramado` si hubo bloqueo).
