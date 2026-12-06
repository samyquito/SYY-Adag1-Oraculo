# Proyecto Oráculo (ADAG1)

Análisis y Diseño de Algoritmos · 2026-B · Grupo 1

Búsqueda de la mejor configuración de prompt para un LLM: se elige un índice
de rol, estrategia, formato, estilo y cierre, más la temperatura, buscando
maximizar la precisión con un presupuesto limitado de consultas al modelo.

> **Estado:** segunda entrega (semanas 7-10), en la rama `segunda-entrega`. La primera entrega
> sigue en la rama `solucion-base`. Búsqueda real completada en Colab (T4, `qwen17b`).

## Resultado

Configuración entregada (`entrega.json`), elegida por Successive Halving:
rol 7, estrategia 0, formato 0, estilo 2, cierre 1, temperatura 0.7.

| Método | Precisión en búsqueda (n = 100) | Generaciones |
| --- | --- | --- |
| Ascenso por coordenadas | 8% | 1800 |
| Successive Halving | **16%** | 968 |
| Backtracking en subespacio | 8% | 1800 |

En validación obtuvo 11,5% (10 de 87). Con `B` = 1803 generaciones por método
el ascenso por coordenadas y el backtracking agotaron el presupuesto antes de terminar; los detalles están en el informe y en `resultados/`.

## Integrantes

- Samuel Fernando Quiroga Tovar
- Yahir Andrés Rangel
- Yonier Vasquez Marin

## Estructura del repositorio

    adag1-oraculo/
    ├── README.md
    ├── requirements.txt
    ├── entrega.json          # mejor configuración encontrada
    ├── experimentos.py       # validación experimental de la segunda entrega (CPU)
    ├── experimentos.ipynb    # el mismo flujo en notebook
    ├── notebooks/
    │   ├── 01_busqueda.ipynb     # cómo se obtuvo la configuración
    │   └── 02_evaluacion.ipynb   # carga entrega.json y evalúa
    ├── src/
    │   ├── busqueda.py           # backtracking, halving y coordenadas
    │   ├── nuevos.py             # recocido simulado, reparto uniforme, UCB1 y oráculo con interacciones
    │   └── oraculo_sintetico.py  # oráculo simulado para pruebas
    ├── tests/                # 50 pruebas sin GPU
    ├── resultados/           # corrida real (registro_*.json) y experimentos sintéticos (e*.json)
    ├── figuras/              # figuras de la segunda entrega
    └── docs/
        ├── manual_tecnico.docx   # manual técnico (documento formal)
        ├── manual_tecnico.md     # versión web del manual
        └── gen_*.py              # generadores del informe y del manual

## Archivos clave de la entrega

| Archivo | Contenido |
| --- | --- |
| `entrega.json` | Grupo, semana y mejor configuración (índices + temperatura) |
| `notebooks/01_busqueda.ipynb` | Método de búsqueda, configuraciones probadas y su precisión, trazas de fallos y validación con `oraculo.validar` |
| `notebooks/02_evaluacion.ipynb` | Carga `entrega.json` y evalúa sobre los datos de prueba reservados a la profesora |
| [`docs/manual_tecnico.docx`](docs/manual_tecnico.docx) | Manual técnico: entorno, arquitectura, funcionamiento, uso, validación, límites y solución de problemas |
| `docs/manual_tecnico.md` | Versión web del manual técnico |

## Segunda entrega: cambios y experimentos

Sobre la solución base se agregaron:

- `src/nuevos.py`: recocido simulado (variante de la sección 4.5), reparto uniforme y
  UCB1 (Algoritmo 4), y `OraculoInteracciones`, un oráculo sintético con interacción entre
  rol y estrategia que produce un óptimo local para el descenso por coordenadas.
- Cambios en `src/busqueda.py`:
  1. `ascenso_coordenadas`: si el presupuesto se agota a mitad de una categoría, adopta la
     mejor opción ya medida cuando supera a la actual (antes la descartaba).
  2. `backtracking`: `base={}` ahora se respeta (antes se reemplazaba por
     `{"temperatura": 0.0}`), lo que permite tratar la temperatura como un nivel más del árbol.
- `experimentos.py` y `experimentos.ipynb`: tiempo frente a tamaño, cociente t/f, pendiente
  log-log, convergencia con el mismo B y comparación del reparto con 20 semillas.
- `tests/test_nuevos.py`: 5 pruebas nuevas (50 en total).

Todos los experimentos usan instancias sintéticas con semilla fija, por lo que los conteos
de generaciones son exactamente reproducibles. Los tiempos dependen de la máquina, pero el
cociente t/f debe mantenerse aproximadamente constante.

## Entorno

- Pruebas locales: Python 3.12 (probado con 3.12.5), sin GPU.
- Búsqueda y evaluación: Google Colab con GPU T4.
- Dependencias: ver `requirements.txt`.

## Cómo ejecutar

Pruebas con el oráculo sintético, sin GPU:

    pip install pytest
    python -m pytest              # 50 pruebas, menos de 1 s

Experimentos de la segunda entrega, en CPU:

    pip install pytest numpy matplotlib
    python experimentos.py        # unos minutos; escribe resultados/e*.json y figuras/*.png

Búsqueda real: abrir `notebooks/01_busqueda.ipynb` en Colab con GPU T4 y seguir sus
secciones. Los resultados quedan en Drive, en `oraculo_g01/`.

Evaluación: abrir `notebooks/02_evaluacion.ipynb` en Colab y usar Ejecutar todo. Lee
`entrega.json` y, si existe, `datos_privados.json`; si no, usa la partición de validación.

## Alcance y limitaciones

La configuración reportada es la mejor encontrada durante la búsqueda, no un
óptimo global demostrado. La evaluación final se hace sobre datos privados a
los que el equipo no tiene acceso.
