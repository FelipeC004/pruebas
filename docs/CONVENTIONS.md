# Convenciones y Estándares del Workspace

Este documento establece las reglas de organización, nomenclatura, control de versiones y documentación para mantener la consistencia a lo largo de los **30 Days 30 Projects**.

---

## 1. Nomenclatura de Carpetas de Proyecto

Todos los proyectos diarios se alojan dentro del directorio `projects/` utilizando el formato **`day-XX-<slug>`** en `kebab-case` (minúsculas y guiones):

- **`XX`**: Número del día con dos dígitos (`01` a `30`), garantizando el ordenamiento cronológico automático en cualquier sistema de archivos y en GitHub.
- **`<slug>`**: Nombre corto y descriptivo del proyecto en 2 a 4 palabras (preferiblemente en inglés o español consistente, sin acentos ni caracteres especiales).

**Ejemplos válidos:**
- `projects/day-01-markdown-table-cli`
- `projects/day-08-pomodoro-state-machine`
- `projects/day-19-realtime-log-analyzer`

---

## 2. Independencia y Aislamiento por Proyecto

Dado que el reto busca **variar de tecnologías y stacks** con dificultad progresiva:

1. **Autonomía:** Cada carpeta `projects/day-XX-<slug>/` debe ser completamente autónoma. No debe depender del código fuente de otros días.
2. **Manifiestos propios:** Si un proyecto requiere dependencias (`package.json`, `pyproject.toml`, `requirements.txt`, `go.mod`, `Cargo.toml`), estas se definen **dentro de la carpeta del proyecto correspondiente**, nunca en la raíz del workspace.
3. **Ejecución limpia:** Cualquier persona que clone el repositorio debe poder entrar a `projects/day-XX-<slug>/`, seguir las instrucciones de su `README.md` local y ejecutar el proyecto sin configuraciones ocultas.

---

## 3. Estructura Interna Estándar de Cada Proyecto

Todo proyecto parte de `templates/project-template/` y mantiene la siguiente estructura base (adaptable según las convenciones del lenguaje elegido):

```text
day-XX-nombre-proyecto/
├── README.md                   # Resumen ejecutivo, stack, instalación y uso rápido
├── docs/
│   ├── ENGINEERING_DOC.md      # Problema, requerimientos, arquitectura, UML y decisiones
│   └── TEST_REPORT.md          # Plan de pruebas, casos, resultados, limitaciones y conclusiones
├── src/                        # Código fuente principal
└── tests/                      # Pruebas unitarias/integración o scripts de verificación
```

> **Nota sobre adaptabilidad:** Si un framework específico (por ejemplo, Vite, Next.js, FastAPI, Rust Cargo) genera su propia estructura de carpetas, se conserva siempre la carpeta `docs/` y el `README.md` del proyecto para mantener el estándar documental uniforme.

---

## 4. Criterio de Proporcionalidad Documental

La documentación debe ser **proporcional a la complejidad del proyecto** para evitar burocracia innecesaria:

| Nivel del Proyecto | Alcance en `ENGINEERING_DOC.md` | Diagramas UML (`Mermaid`) | Alcance en `TEST_REPORT.md` |
| :--- | :--- | :--- | :--- |
| **Básico (`★☆☆`)** | Problema claro, 3-5 RF, 1-2 RNF, diseño modular conciso, 1-2 decisiones técnicas. | Opcional (solo si aclara un flujo o estructura no trivial). | Tabla de 3-5 casos de prueba (camino feliz + casos borde) y aprendizajes. |
| **Intermedio (`★★☆`)** | Problema, alcance (In/Out), RF/RNF completos, arquitectura por componentes, decisiones con alternativas. | Recomendado (1 diagrama de secuencia, flujo, estados o clases). | Casos de prueba unitarios/funcionales, validación de errores y limitaciones. |
| **Avanzado (`★★★`)** | Especificación detallada, arquitectura en capas/módulos, contratos de datos y trade-offs técnicos. | Requerido (al menos 1-2 diagramas UML que modelen arquitectura y comportamiento). | Suite de pruebas automatizadas + matriz de validación, análisis de deuda técnica. |

---

## 5. Convenciones de Git y Commits

Se utiliza el formato **Conventional Commits** con el número del día como *scope* (`day-XX`) para mantener un historial limpio y trazable:

```text
<tipo>(day-XX): <descripción breve en imperativo>
```

### Tipos principales:
- `docs(day-XX)`: Definición de requerimientos, diseño, UML o reporte de pruebas.
- `feat(day-XX)`: Implementación funcional del proyecto del día.
- `test(day-XX)`: Adición o ejecución de pruebas automatizadas.
- `fix(day-XX)`: Corrección de errores detectados durante la validación.
- `chore(workspace)`: Ajustes en plantillas, `PROGRESS.md` o configuración global.

**Ejemplo de flujo de commits en un día:**
1. `docs(day-01): define problem statement, requirements and design`
2. `feat(day-01): implement core logic and CLI interface`
3. `test(day-01): add unit tests and record validation report`
4. `chore(workspace): mark day-01 as completed in PROGRESS.md`
