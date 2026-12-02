# Registro Global de Decisiones del Workspace (ADR Log)

## Alcance de este Documento (Global vs. Local)

Para mantener este registro realmente útil y libre de ruido:

1. **Aquí (`docs/ADR_LOG.md`) SOLO se registran decisiones transversales** que afectan a todo el workspace, la estructura del monorepo, el flujo de trabajo o las reglas generales del reto.
2. **Las decisiones técnicas de cada proyecto diario NUNCA van aquí:** se documentan dentro de la carpeta del propio proyecto (`projects/day-XX-slug/docs/ENGINEERING_DOC.md`), y **únicamente cuando son decisiones con trade-offs reales** (si una decisión es trivial u obvia, no se redacta un ADR).

---

## ADR-001: Monorepo Multi-Stack con Proyectos Autónomos

- **Fecha:** 2026-11-28
- **Estado:** Aceptado
- **Contexto:** Se desarrollarán 30 proyectos variando stacks y lenguajes con dificultad progresiva.
- **Decisión:** Un único repositorio Git donde cada día vive aislado en `projects/day-XX-<slug>/` con sus propias dependencias y configuración local.
- **Consecuencia:** Cero colisiones entre entornos de distintos días y seguimiento centralizado en un solo lugar.

---

## ADR-002: Documentación Proporcional y Sin Relleno ("No Checkbox Documentation")

- **Fecha:** 2026-11-28
- **Estado:** Aceptado
- **Contexto:** En proyectos pequeños de 1 día existe el riesgo de que la documentación se vuelva burocrática (llenar tablas vacías, forzar diagramas UML innecesarios o justificar decisiones triviales).
- **Decisión:**
  - Las plantillas en `templates/project-template/` son una **guía de estructura, no un formulario obligatorio**.
  - **Diagramas UML (Mermaid):** Solo se incluyen cuando modelan una estructura, flujo o estado que no es evidente leyendo el código. Si no aportan claridad real, se omiten sin más.
  - **Decisiones técnicas locales:** Solo se documentan aquellas donde hubo una elección real con *trade-offs* (por ejemplo, seguridad al mover archivos, elección de algoritmo, diseño de estado). Las decisiones triviales se omiten.
- **Consecuencia:** Documentación más corta, honesta y de mayor valor técnico por línea escrita.
