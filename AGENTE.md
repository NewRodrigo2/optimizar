## Especificaciones del proyecto

## Problema

- Compartir archivos directamente con un agente puede requerir más tokens de los necesarios.
- Los archivos suelen estar distribuidos en carpetas y subcarpetas, por lo que compartirlos uno por uno resulta inconveniente.

## Objetivo

Crear una aplicación que procese un archivo o una carpeta con sus subcarpetas y genere un archivo `MemoriaOptimizada.md` compacto y entendible para un agente. Debe conservar la información necesaria para comprender el proyecto y las relaciones entre sus archivos, sin inventar contenido. La única información añadida que no provenga de los archivos será la fecha de generación.

## Requisitos

- Implementar una aplicación de escritorio para Windows con Python y Tkinter.
- Permitir introducir manualmente la ruta de un archivo o de una carpeta.
- Al recibir una carpeta, recorrer sus subcarpetas.
- Procesar archivos de texto reconocibles y omitir archivos binarios.
- En archivos `.md` y `.txt`, quitar marcadores de formato, viñetas y espacios redundantes que no aporten significado, conservando el texto y su puntuación.
- Mantener intactos los bloques de código dentro de archivos Markdown y el contenido de archivos de código y configuración.
- Omitir carpetas ocultas y carpetas generadas comunes, como `.git`, `venv`, `node_modules` y `__pycache__`.
- Trabajar completamente en local, sin API ni servicios externos de IA.
- Usar extracción estructurada y determinista del contenido (por ejemplo, encabezados, símbolos, referencias, estructura y contenido clave). No generar afirmaciones que no estén respaldadas por los archivos.
- Organizar el Markdown con un índice de rutas, información fiel por archivo y relaciones o dependencias que puedan detectarse, sin viñetas decorativas.
- Incluir la fecha de generación en `MemoriaOptimizada.md`.
- Guardar el resultado en el Escritorio y reemplazar automáticamente el `MemoriaOptimizada.md` anterior, sin pedir confirmación.
- Si un archivo no se puede leer, indicarlo en el Markdown y continuar procesando los demás.
- No imponer un límite de tamaño salvo que sea necesario.