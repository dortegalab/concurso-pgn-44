# Concurso PGN — preparación personal

Aplicación de estudio en Streamlit. No utiliza API de OpenAI ni otro servicio de IA, y no requiere una clave de API. El modo adaptativo funciona localmente mediante reglas basadas en las respuestas anteriores.

## Iniciar en tu computador

Requisitos: Python 3.12.

Desde una terminal, en la carpeta que contiene `app.py`:

```bash
python -m venv .venv
```

Activa el entorno virtual:
- macOS / Linux: `source .venv/bin/activate`
- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Abre la dirección local que indique la terminal (normalmente http://localhost:8501).

## Qué incluye

- Simulacros con cantidad configurable, filtros temáticos y tiempo opcional.
- Práctica adaptativa: pendientes de repaso antes que preguntas no vistas; las preguntas acertadas recientemente quedan al final de la prioridad.
- Repasar errores: últimas respuestas incorrectas u omitidas.
- Revisión con explicación y fuente, historial y desempeño por tema.
- Banco importable y exportable en CSV; archivado de preguntas de demostración.
- Respaldo JSON completo y restauración con confirmación.
- Almacenamiento SQLite local; los intentos guardados conservan una copia de la pregunta que se evaluó.

## Cargar el banco real

Una instalación nueva incluye 30 ejercicios originales, 10 de prevención general y 20 casos adicionales. Consulta Guia_44.md para ver fuentes y límites. El diagnóstico inicial toma dos casos por tema. El modo adaptativo bloquea la primera elección y explica la respuesta inmediatamente.

Para actualizar una instalación con historial, descarga el respaldo primero. Una base existente conserva sus preguntas. Importa el CSV de 20 casos si ya tienes los 10 de prevención, o data/banco44.csv si aún no tienes ninguno. Archiva las demostraciones desde Banco de preguntas. Restaurar un respaldo reemplaza el banco completo. Evita importar el mismo lote dos veces.

En Banco de preguntas se puede descargar una plantilla y cargar un archivo CSV UTF-8 delimitado por coma o punto y coma. Los encabezados son:

```
id,tema,subtema,dificultad,pregunta,opcion_a,opcion_b,opcion_c,opcion_d,correcta,explicacion,fuente
```

- `id`: identificador único, no reutilizar.
- `dificultad`: Básica, Intermedia o Avanzada.
- `correcta`: A, B, C o D.
- `fuente`: referencia concreta: documento, artículo, página, enlace u otra evidencia.
- Todos los campos son obligatorios y las cuatro opciones deben ser diferentes.
- La importación no modifica preguntas existentes; los ID duplicados se rechazan.
- El banco no valida la veracidad jurídica de lo importado: esta revisión corresponde al usuario.

## Despliegue en Streamlit Community Cloud

El código está preparado para un repositorio de GitHub: sube los contenidos de esta carpeta (no la base SQLite personal ni secretos), selecciona el repositorio y `app.py` como archivo principal y elige Python 3.12 si el panel te permite seleccionar la versión. Este paquete no realiza el despliegue ni crea una cuenta automáticamente.

La aplicación está diseñada para **una sola persona**. Si vas a alojarla, restringe el acceso y configura una contraseña fuerte mediante el secreto `APP_PASSWORD` en la configuración de la aplicación (o variable de entorno del mismo nombre). Ejemplo de formato, sustituyendo el texto por una contraseña real y privada:

```toml
APP_PASSWORD = "elige-una-contrasena-propia-larga"
```

No subas secretos ni la base de datos al repositorio. La contraseña es una protección básica de un solo usuario; no es un sistema de cuentas ni autenticación multiusuario de producción. Sin configurar la contraseña, quien pueda acceder a la aplicación podrá ver y modificar el mismo banco e historial.

El disco de un alojamiento gratuito puede reiniciarse; guarda respaldos periódicamente desde la pantalla Respaldos. Un ejercicio en curso vive en la sesión del navegador y puede perderse si la sesión se cierra; los intentos finalizados se guardan en SQLite. La calificación es un porcentaje simple de aciertos del ejercicio, no una nota oficial ni una predicción de selección.

## Verificar el motor

```bash
python -m unittest discover -s tests -v
```

El motor fue probado con un archivo temporal: inicialización, cálculo de puntaje, finalización por tiempo, repaso adaptativo, rechazo de IDs duplicados, exportación y restauración de respaldos. Se probó también el flujo de interfaz con Streamlit AppTest. No se ha desplegado públicamente.
