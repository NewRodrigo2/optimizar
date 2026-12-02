# Optimizador de memoria para agentes

Aplicación local de escritorio para reunir el contenido de un archivo o proyecto en `MemoriaOptimizada.md`, con un índice y estructura detectable para facilitar su lectura por un agente.

## Requisitos

- Windows
- Python 3.10 o posterior, con Tkinter disponible

No requiere paquetes externos ni envía archivos a servicios remotos.

## Uso

1. Ejecuta `py app.py`.
2. Escribe la ruta de un archivo o carpeta.
3. Pulsa **Generar MemoriaOptimizada.md**.

El resultado se guarda en el Escritorio. Si ya existe un `MemoriaOptimizada.md`, se reemplaza automáticamente.

## Procesamiento

- Recorre subcarpetas y omite carpetas ocultas, `.git`, `venv`, `.venv`, `node_modules` y `__pycache__`.
- Omite archivos binarios y conserva archivos de texto que pueda decodificar.
- Detecta encabezados Markdown, símbolos e importaciones o referencias explícitas cuando reconoce su sintaxis.
- En archivos `.md` y `.txt`, quita marcadores de formato, viñetas y espacios redundantes, conservando el texto y su puntuación. Mantiene intactos los bloques de código Markdown.
- Conserva intacto el contenido de archivos de código y configuración.
- No genera resúmenes semánticos: sin un modelo de IA no es posible resumir arbitrariamente el contenido y garantizar que no se omita información importante.
- Si un archivo no se puede leer, lo indica en el resultado y continúa con los demás.

## Pruebas

Ejecuta `py -m unittest discover -s tests` desde la carpeta del proyecto.

## Ejecutable de Windows

GitHub Actions genera `OptimizadorMemoria.exe` automáticamente al subir cambios a la rama `main`. También puedes iniciar la generación manualmente desde la pestaña **Actions**, seleccionando **Build Windows executable** y pulsando **Run workflow**.

Cuando termine correctamente, abre la ejecución y descarga el artefacto `OptimizadorMemoria-Windows`. Extrae el `.exe` del ZIP para ejecutarlo en Windows sin instalar Python.
