# Escuela de preparación PGN 2026 · Edición 5

Práctica independiente para las convocatorias 44 y 142. El acceso público funciona sin API, cuentas ni base de datos externa. Las fichas orientan la preparación. El material no reproduce pruebas oficiales ni garantiza la cobertura de ejes individualizados.

## Actualizar desde la versión 3 o 4

1. Termina el ejercicio y descarga el JSON de progreso antes de actualizar. Conserva una copia local.
2. Descomprime el ZIP. En tu repositorio de GitHub abre Add file → Upload files. Arrastra el contenido extraído, incluidas las carpetas data y tests. El archivo app.py debe quedar directamente en la raíz. No subas el ZIP, tus archivos de respuestas o tus respaldos.
3. Guarda los cambios en la rama conectada a Streamlit y conserva el punto de entrada app.py. Si el navegador omite .streamlit/config.toml y .gitignore, conserva los del repositorio. La aplicación funciona sin esos dos archivos.
4. Cuando aparezca Edición 5, elige la 44. En Respaldos sube tu archivo personal guardado en la versión anterior. Revisa el número de ejercicios, confirma el reemplazo y pulsa Recuperar progreso. Verifica el resultado en Mi progreso.

El archivo de la 44 solo sirve para la 44. Guarda un archivo por convocatoria. Los datos de esta sesión se conservan al cambiar de cargo mientras la pestaña siga conectada. Recargar o cerrar puede borrar la sesión. El JSON conserva hasta mil ejercicios terminados de cada ruta y el CSV es de consulta. Usa la edición 5 para importar los respaldos generados con preguntas nuevas.

## Qué incluye

Cada ruta cuenta con 15 módulos comunes, 12 temas de aplicación y un taller de competencias. Hay 708 enunciados distintos. Las dos rutas comparten 195, cada ruta suma 250 ejercicios propios del banco previo y añade siete situaciones en la 44 o seis en la 142. La 44 ofrece 452 preguntas y la 142 ofrece 451. Las actividades de Formación y los simulacros usan ese mismo banco.

En data están los dos cuadernos, los contenidos, las preguntas y la revisión del banco anterior. El informe revision.csv cubre 650 registros. En 142 se recalcularon resultados, 228 se revisaron por familias de reglas y 280 se contrastaron por coherencia con los casos. Se conservaron los identificadores y las letras correctas anteriores. Se ajustaron redondeos, explicaciones y opciones de lectura crítica. En los registros de ese último tipo el historial reconstruye las opciones con el texto actualizado.

La revisión no equivale a un dictamen jurídico individual. Verifica las fuentes primarias y las novedades del concurso. Persisten variantes de ejercicios con estructuras parecidas. El modo Simulacro prioriza conjuntos diferentes de opciones y casos antes de repetir. Los talleres de cinco preguntas conservan el caso completo. La mezcla de temas y las competencias son ejercicios pedagógicos sin ponderación oficial.

## Prueba local con Python 3.12

Desde la carpeta raíz ejecuta

```
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m streamlit run app.py
```

Para actualizar los cuadernos de forma independiente, reemplaza los PDF dentro de data conservando sus nombres. Las lecturas interactivas están en formacion.json y lecciones.json. Si se configura APP_PASSWORD, la aplicación solicitará contraseña. No publiques secretos ni datos de aspirantes.
