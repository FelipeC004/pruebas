# 30 Days 30 Projects

> **Un proyecto diario durante 30 días:** Desarrollo asistido por IA aplicando buenas prácticas de ingeniería de software, diseño técnico estructurado, validación formal y aprendizaje iterativo.

---

## Propósito del Reto

El reto **30 Days 30 Projects** consiste en diseñar, implementar, probar y documentar un proyecto de software independiente cada día durante 30 días.

Más allá de escribir código rápidamente con asistencia de Inteligencia Artificial, el enfoque central es tratar cada entrega como una **pieza de ingeniería informática a escala acotada**:

1. **Rigor técnico proporcional:** Definir qué problema se resuelve, cuáles son los límites del alcance, qué decisiones arquitectónicas se toman y cómo se valida que el software funciona correctamente.
2. **Diversidad tecnológica:** Variar los stacks, lenguajes y paradigmas (Web Frontend, Backend/APIs, CLI, Automatización, Procesamiento de Datos, etc.) priorizando tecnologías relevantes en la industria real.
3. **Dificultad progresiva:** Escalar gradualmente la complejidad técnica, arquitectónica y de validación a lo largo de las cuatro etapas del reto.
4. **IA como copiloto de ingeniería:** Utilizar la IA para acelerar la implementación sin delegar el criterio técnico, la revisión de calidad ni el diseño de pruebas.

---

## Estructura del Workspace

```text
30DAYS30PROJECTS/
├── README.md                           # Visión general, metodología y guía del workspace
├── PROGRESS.md                         # Tablero central y bitácora diaria de los 30 días
├── .gitignore                          # Reglas de exclusión multi-stack para Git
├── docs/                               # Guías y estándares transversales del reto
│   ├── CONVENTIONS.md                  # Convenciones de nombres, ramas, commits y flujo diario
│   ├── DEFINITION_OF_DONE.md           # Checklist de finalización y control de calidad por proyecto
│   └── ADR_LOG.md                      # Registro de decisiones técnicas transversales del workspace
├── templates/
│   └── project-template/               # Plantilla base reutilizable para cada nuevo día
│       ├── README.md                   # Presentación rápida, stack e instrucciones de ejecución
│       ├── docs/
│       │   ├── ENGINEERING_DOC.md      # Especificación, diseño, UML y decisiones técnicas
│       │   └── TEST_REPORT.md          # Plan de pruebas, casos, resultados y limitaciones
│       ├── src/                        # Directorio para el código fuente del proyecto
│       └── tests/                      # Directorio para pruebas automatizadas o scripts de validación
└── projects/                           # Contenedor de los 30 proyectos independientes
    └── day-XX-nombre-proyecto/         # (Se crean día a día a partir de la plantilla)
```

---

## Progresión del Reto

El reto se divide en bloques de dificultad y alcance crecientes (las ideas específicas se definen antes de iniciar cada día o bloque):

| Fase | Días | Nivel | Enfoque de Ingeniería |
| :--- | :---: | :---: | :--- |
| **Fase 1: Fundamentos y Micro-herramientas** | 01 – 07 | Básico (`★☆☆`) | Lógica clara, modularidad, manejo de entradas/salidas, UI/CLI limpios y pruebas de casos borde básicos. |
| **Fase 2: Componentes Interactivos y Datos** | 08 – 15 | Intermedio (`★★☆`) | Persistencia local, consumo/diseño de APIs, gestión de estado, asincronía y diagramas de flujo/secuencia. |
| **Fase 3: Sistemas Integrados y Full-Stack** | 16 – 23 | Intermedio-Alto (`★★☆` / `★★★`) | Arquitecturas cliente-servidor, concurrencia, seguridad básica, contratos de datos y pruebas de integración. |
| **Fase 4: Aplicaciones Avanzadas** | 24 – 30 | Avanzado (`★★★`) | Diseño arquitectónico completo, optimización de rendimiento, patrones de diseño y validación exhaustiva. |

---

## Flujo de Trabajo Diario

Cada día sigue un ciclo de ingeniería ligero en **5 pasos**:

```mermaid
flowchart LR
    A["1. Inicializar\n(Copiar plantilla)"] --> B["2. Especificar y Diseñar\n(ENGINEERING_DOC.md)"]
    B --> C["3. Implementar\n(src/ + IA)"]
    C --> D["4. Probar y Validar\n(tests/ + TEST_REPORT.md)"]
    D --> E["5. Cerrar y Registrar\n(DoD + PROGRESS.md)"]
```

1. **Inicializar:** Crear la carpeta `projects/day-XX-slug/` copiando el contenido de `templates/project-template/`.
2. **Especificar y Diseñar:** Completar las secciones de problema, requerimientos, arquitectura y decisiones en `docs/ENGINEERING_DOC.md` (incluyendo diagramas UML en Mermaid cuando aporten claridad).
3. **Implementar:** Desarrollar la solución dentro de `src/` manteniendo el alcance acotado a un día.
4. **Probar y Validar:** Ejecutar los casos de prueba (automatizados o manuales estructurados) y documentar resultados, limitaciones y aprendizajes en `docs/TEST_REPORT.md`.
5. **Cerrar y Registrar:** Verificar la lista de control en [`docs/DEFINITION_OF_DONE.md`](docs/DEFINITION_OF_DONE.md) y actualizar [`PROGRESS.md`](PROGRESS.md).

---

## Índice Rápido de Documentos Clave

- **[Tablero de Progreso (`PROGRESS.md`)](PROGRESS.md):** Estado actual del reto, métricas y enlaces a cada día.
- **[Convenciones y Estándares (`docs/CONVENTIONS.md`)](docs/CONVENTIONS.md):** Nomenclatura de carpetas, commits y estándares de documentación.
- **[Definición de Terminado (`docs/DEFINITION_OF_DONE.md`)](docs/DEFINITION_OF_DONE.md):** Checklist para dar por completado un proyecto diario.
- **[Registro de Decisiones (`docs/ADR_LOG.md`)](docs/ADR_LOG.md):** Decisiones arquitectónicas y metodológicas globales del reto.
- **[Plantilla de Proyecto (`templates/project-template/`)](templates/project-template/README.md):** Punto de partida para cada nuevo proyecto.
