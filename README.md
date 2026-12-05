# 30 Days, 30 Projects

Reto personal: construir 30 proyectos pequeños en 30 días para practicar programación e ingeniería de software de verdad, variando tecnologías y subiendo la dificultad de a poco.

La idea no es acumular código generado en piloto automático, sino usar IA como herramienta de apoyo mientras yo analizo los problemas, tomo decisiones técnicas, escribo código, pruebo lo que hago y documento solo lo que realmente aporta valor.

## Cómo está organizado el repo

Cada día vive en su propia carpeta independiente dentro de `projects/`, con sus propias dependencias y su propia documentación, para poder cambiar de lenguaje o stack sin mezclar nada.

```text
30DAYS30PROJECTS/
├── README.md                  # Este archivo
├── PROGRESS.md                # Estado real de los 30 días y bitácora
├── docs/
│   ├── CONVENTIONS.md         # Nombres, estructura y commits
│   ├── DEFINITION_OF_DONE.md  # Checklist práctico para cerrar cada proyecto
│   └── ADR_LOG.md             # Decisiones globales del workspace
├── templates/
│   └── project-template/      # Base para arrancar cada día
└── projects/
    └── day-XX-nombre/         # Un proyecto autónomo por carpeta
```

## Cómo trabajo cada día

1. **Analizar el problema:** Definir qué hace el proyecto, qué queda fuera del alcance y qué casos borde pueden romperlo.
2. **Diseñar:** Elegir stack y dividir el código en módulos simples (sin burocracia ni diagramas forzados).
3. **Implementar:** Construir la solución paso a paso dentro de `projects/day-XX-nombre/`.
4. **Probar y cerrar:** Validar que funcione bien, anotar limitaciones reales y actualizar [`PROGRESS.md`](PROGRESS.md).

## Progresión (4 bloques)

El reto avanza en 4 etapas temáticas subiendo complejidad de a poco:

1. **Semana 1 (Días 01–07):** Automatización local y CLIs.
2. **Semana 2 (Días 08–15):** APIs, bases de datos y backend.
3. **Semana 3 (Días 16–23):** Interfaces interactivas y fullstack.
4. **Semana 4 (Días 24–30):** Sistemas avanzados, concurrencia e IA.

## Enlaces útiles

- **[Progreso y bitácora (`PROGRESS.md`)](PROGRESS.md)**
- **[Convenciones (`docs/CONVENTIONS.md`)](docs/CONVENTIONS.md)**
- **[Criterio de cierre (`docs/DEFINITION_OF_DONE.md`)](docs/DEFINITION_OF_DONE.md)**
- **[Decisiones del workspace (`docs/ADR_LOG.md`)](docs/ADR_LOG.md)**
- **[Plantilla base (`templates/project-template/`)](templates/project-template/README.md)**
