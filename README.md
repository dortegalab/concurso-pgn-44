# Concurso PGN 44 · versión pública 3

Simulador independiente de estudio para el cargo de Asesor 1AS-19. No representa a la Procuraduría ni a la Universidad de Antioquia. No requiere API de IA.

## Actualización desde la versión 2

1. Conserva una copia de los archivos anteriores del repositorio. No publiques bases SQLite ni respaldos de respuestas.
2. Descomprime el ZIP. En la raíz del repositorio reemplaza app.py, Guia_44.md, README.md y las carpetas data y tests con sus rutas originales. El motor engine.py, requirements.txt, .gitignore y .streamlit/config.toml se conservan sin cambios. Si arrastras las carpetas, verifica especialmente que aparezca data/banco44.csv.
3. Confirma el cambio. Cuando Streamlit recargue, verifica 300 preguntas, diagnóstico de 20 casos y el botón Guardar mi progreso. No se requiere crear secretos para el acceso público.
4. Prueba una sesión en otra ventana privada. Los ejercicios de la primera no deberían aparecer en la segunda.

## Progreso individual

La aplicación usa memoria de sesión de Streamlit. Al cerrar o recargar la pestaña puede perderse el progreso. Antes de salir, guarda el JSON personal en Respaldos. Cárgalo allí para continuar. Solo se guardan intentos terminados. El archivo contiene respuestas, fechas y duración. No lo subas a GitHub. Límite de importación de 12 MB y 1.000 intentos recientes. Para estudiar durante períodos largos conserva varias copias. La app recalcula los aciertos a partir del banco activo.

Esta interfaz no lee ni modifica la antigua base compartida y no admite restaurar respaldos colectivos. El motor mantiene sus funciones heredadas de SQLite para compatibilidad. Quien administra GitHub actualiza el contenido en data/banco44.csv. Conserva los identificadores si no cambió el significado de la pregunta y asigna otros nuevos si cambia la clave.

## Ejecución local con Python 3.12

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

Para ejecutar las pruebas desde esta carpeta usa python -m unittest discover -s tests -v.

## Alcance

30 casos originales revisados, 198 ejercicios de clasificación y aplicación construidos en 11 familias de 18 situaciones, y 72 variantes de cálculo en 6 familias. La repetición de opciones o estructuras permite contrastar hechos y reglas. La selección es pedagógica. Se recomienda revisión jurídica independiente de las claves antes de usar el material para evaluar a terceros. Consulta Guia_44.md.
