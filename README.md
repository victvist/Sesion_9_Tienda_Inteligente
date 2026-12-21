# Sesión 9. Tienda inteligente: de Colab a una aplicación web

## 1. Qué vamos a construir

Una aplicación que estima cuántas unidades venderá una tienda al día siguiente. El usuario escribe precio, promoción y ventas recientes; el modelo devuelve una estimación. Después se puede registrar la venta real y observar el error.

El proyecto contiene una base ficticia de **600 días**, un modelo entrenado, una interfaz Streamlit, una API FastAPI de demostración, un informe Excel con gráficos y un flujo de pruebas automáticas. No requiere Apps Script, Google Sheets, Gemini, claves de proveedores de IA ni GPU. La API propia se prueba dentro del notebook; no se publica en internet en la actividad básica.

### Resultado esperado de aprendizaje

Comprender la diferencia entre entrenar un modelo, guardarlo, integrarlo en una aplicación, publicar esa aplicación y vigilar cómo funciona.

### Alcance real

- Colab: datos, entrenamiento, evaluación y pruebas internas de la API.
- Streamlit Community Cloud: publicación de una interfaz que usa directamente el modelo.
- GitHub Actions: pruebas y construcción de una imagen Docker al activar el flujo incluido.
- AWS y escalabilidad: ampliación docente; no se aprovisionan recursos ni se simula que ya están desplegados.
- La página no consume una URL pública FastAPI. Ambas alternativas comparten `motor.py` y `artifacts/modelo.json`.
- El monitoreo visible es de cada sesión del navegador, no un sistema central de auditoría. No hay reentrenamiento automático al introducir datos.

## 2. Antes de comenzar

Necesitas navegador, internet, cuenta de Google para Colab y, para publicar, cuentas de GitHub y Streamlit Community Cloud.

1. Descarga `Sesion_9_Tienda_Inteligente_Colab.ipynb`.
2. Guarda también `Tienda_Inteligente_Sesion_9.zip` como copia lista para publicar. El notebook puede recrear ese ZIP completo.
3. No subas el ZIP como si fuera una página web: primero hay que extraerlo.
4. Puedes completar la parte Colab sin crear cuentas adicionales. GitHub y Streamlit se utilizan después.

## 3. Abrir el notebook desde cero

1. Abre https://colab.research.google.com/ .
2. Inicia sesión con tu cuenta de Google.
3. En la ventana de apertura, selecciona **Subir**. Si no aparece: **Archivo → Abrir cuaderno → Subir**.
4. Selecciona `Sesion_9_Tienda_Inteligente_Colab.ipynb`.
5. Si quieres conservar una copia, utiliza **Archivo → Guardar una copia en Drive**.
6. Presiona **Conectar** en la esquina superior derecha.
7. Utiliza el entorno normal de CPU. No necesitas GPU.
8. Ejecuta las celdas de arriba hacia abajo, con el triángulo a su izquierda o con **Mayús + Enter**.
9. Las celdas de texto explican; las celdas de código ejecutan. No pegues la salida de una celda dentro de otra.

La primera celda crea una carpeta de trabajo en `/content/Tienda_Sesion_9`. Son archivos de la máquina temporal de Colab; la última celda descarga el proyecto para conservarlo.

## 4. Qué hace cada una de las 14 celdas de código

### Celda 1. Crear los archivos del proyecto

Ejecuta esta celda completa. Es larga porque contiene el código de varios archivos, ya preparado. No necesitas separarlo ni escribir archivos a mano. Al terminar aparecerá la carpeta y el número de archivos creados.

Incluye `motor.py`, `datos.py`, `entrenar.py`, `api.py`, `app.py`, `requirements.txt`, `test_proyecto.py`, `Dockerfile` y las configuraciones. Todavía no se entrena el modelo.

### Celda 2. Instalar dependencias

Instala las herramientas que necesita el ejercicio. Puede tardar varios minutos. Espera a que termine antes de continuar.

Si Colab solicita explícitamente reiniciar la sesión después de instalar, usa su botón de reinicio y **continúa desde la celda 3**. No borres la carpeta de trabajo. La celda 3 vuelve a situarse en ella. Un simple aviso de versiones no significa por sí solo que el ejercicio haya fallado; un error en rojo que detiene la celda sí debe revisarse.

### Celda 3. Preparar Python

Importa las herramientas y verifica las versiones. La instrucción `import` permite usar una biblioteca instalada. Esta celda no debe generar una predicción.

### Celda 4. Crear y revisar 600 registros

`crear_base()` genera los datos con una semilla fija: un punto de partida que permite repetir la misma simulación. La tabla visible muestra las primeras 10 filas; el mensaje confirma que existen 600. Ver 10 filas no significa que solo se hayan creado 10.

| Columna | Significado |
|---|---|
| `fecha` | Día cuyas ventas queremos estimar. |
| `precio` | Precio unitario planeado, en MXN. |
| `promocion` | 0 = no habrá promoción; 1 = sí habrá. |
| `ventas_ayer` | Unidades vendidas el día anterior. |
| `promedio_7_dias` | Promedio de los 7 días anteriores, sin incluir el día objetivo. |
| `fin_de_semana` | 1 = sábado o domingo; 0 = lunes a viernes. |
| `unidades_vendidas` | Venta real que el modelo debe aprender a estimar. |

El generador utiliza una fórmula ficticia y añade variación aleatoria. Esto permite practicar sin utilizar información de clientes. El modelo no conoce esa fórmula: aprende a partir de las filas.

### Celda 5. Entrenar y evaluar

Se utilizan los **primeros 480 días** para aprender y los **120 posteriores** para comprobar las predicciones. No se mezclan aleatoriamente fechas futuras con fechas pasadas.

Se entrena `StandardScaler + Ridge`: el primer paso coloca las columnas en escalas comparables y el segundo aprende una relación numérica con una penalización que modera los coeficientes. Para esta sesión lo relevante es guardar y utilizar el modelo, no comparar muchos algoritmos.

Resultados obtenidos al verificar el material:

| Indicador | Resultado aproximado | Lectura sencilla |
|---|---:|---|
| MAE | 5.07 unidades | La diferencia absoluta media fue de unas 5 unidades. |
| RMSE | 6.25 unidades | Resume los errores dando más peso a las diferencias grandes. |
| R² | 0.576 | En esta prueba explica alrededor del 57.6 % de la variación respecto a una predicción constante basada en la media de los valores reales de prueba. No es porcentaje de aciertos. |
| MAE de la referencia | 8.84 unidades | Si dijéramos «mañana se venderá lo mismo que ayer», el error medio sería mayor. |

Son resultados sobre datos sintéticos. El MAE no significa que todas las predicciones fallen exactamente por 5 unidades ni que ese sea un máximo.

**Qué información conoce el modelo al predecir:** se evalúa un día por adelantado, usando las ventas reales ya disponibles hasta el día anterior. No es un pronóstico de los próximos 120 días hecho desde una única fecha.

### Celda 6. Leer las tres gráficas

1. **Historial:** eje horizontal = fecha; vertical = unidades. La línea vertical marca dónde empieza la prueba.
2. **Real frente a predicción:** compara los 120 días de prueba. Cuanto más cercanas estén las líneas, menores serán las diferencias de ese día. Son mediciones continuas, no clases ni porcentajes de aciertos.
3. **Errores con signo:** calcula real menos predicción. Positivo = se vendió más de lo previsto; negativo = se predijo de más. El cero representa coincidencia.

### Celda 7. Revisar el modelo guardado

Muestra versión, columnas y fecha de evaluación. El modelo se guarda en `artifacts/modelo.json`, que contiene los coeficientes aprendidos, las medias y las escalas. `cargar_modelo()` lee esos números. No vuelve a entrenar.

Esta exportación sencilla sirve para el modelo lineal concreto de la práctica; no es una receta universal para exportar cualquier árbol o red neuronal. El código verifica que las predicciones exportadas coincidan con las del modelo entrenado, salvo el redondeo.

### Celda 8. Hacer una consulta

Ejemplo incluido:

```python
ejemplo = {
    "precio": 250,
    "promocion": 0,
    "ventas_ayer": 40,
    "promedio_7_dias": 40,
    "fin_de_semana": 0,
}
salida = predecir(ejemplo)
print(salida)
```

Produce aproximadamente **38.49 unidades**, que la interfaz presenta como **38 unidades**. `version_modelo` indica qué versión hizo el cálculo. `advertencias` aparece vacío si los datos se encuentran dentro de los intervalos observados al entrenar.

Cambia `promocion` a 1 y vuelve a ejecutar para explorar un escenario. Las diferencias corresponden al comportamiento aprendido de esta simulación; no constituyen evidencia causal sobre promociones reales.

### Celda 9. Probar FastAPI sin publicar un servidor

`TestClient` permite enviar solicitudes a la aplicación dentro de Python. No se obtiene una dirección pública y no hay que abrir puertos ni utilizar túneles.

La celda crea una clave aleatoria de demostración en una variable de entorno y la usa internamente. No es una clave Gemini, no se muestra y no tienes que escribir una.

| Solicitud | Código esperado | Significado |
|---|---:|---|
| Estado de `/salud` | 200 | El servicio puede leer el modelo. |
| Predicción con clave y datos válidos | 200 | La solicitud se procesó correctamente. |
| Predicción sin clave | 401 | Falta autorización. |
| Precio negativo con clave correcta | 422 | Se recibió un dato que no cumple las reglas. |

Estos resultados son intencionales. Un 422 en la prueba de precio negativo indica que la validación funcionó. Si se intentara utilizar la API sin configurar la variable `API_ACCESS_KEY`, devolvería 503. El número 200 confirma una respuesta técnica correcta; no demuestra que la predicción vaya a acertar.

### Celda 10. Observar 30 consultas de demostración

Envía 30 solicitudes consecutivas dentro del notebook y construye una tabla de tiempos, estados y predicciones. Se mide el procesamiento local de prueba; no la latencia de internet. No es una prueba de carga ni demuestra capacidad para 30 usuarios simultáneos.

Al finalizar agrega la hoja `Monitoreo_API` al informe Excel. Los tiempos varían entre computadoras y ejecuciones.

### Celda 11. Comparar una consulta con una venta real

En clase suponemos que se vendieron 43 unidades. Si el modelo estimó 38.49, el error absoluto es **4.51 unidades**. Esta cifra es inventada para ilustrar cómo se completa un registro cuando llega el resultado real.

La diferencia se calcula con la predicción sin redondear a entero. El ejemplo no modifica el modelo ni permite estimar su calidad general con un solo caso. Se añade la hoja `Observacion_clase` al informe Excel.

### Celda 12. Ejecutar las pruebas automáticas

Ejecuta **11 pruebas**, incluidas la coherencia de los datos históricos, conservación del modelo exportado, validación, autorización, respuestas API y una interacción de Streamlit.

La salida esperada es `11 passed`. Los puntos representan pruebas superadas. Puede aparecer algún aviso de compatibilidad de bibliotecas; la señal relevante es que todas las pruebas terminen superadas. Si aparece `failed`, revisa esa prueba antes de publicar.

Estas pruebas comprueban el comportamiento definido para la práctica; no certifican seguridad de producción ni ausencia de todos los posibles defectos.

### Celda 13. Empaquetar el proyecto

Crea `Tienda_Inteligente_Sesion_9.zip` fuera de la carpeta del proyecto para no incluir el propio ZIP dentro de sí mismo. Contiene código, base, modelo, Excel, imágenes, pruebas y configuraciones. No guarda la clave temporal de la API.

### Celda 14. Descargar

Inicia la descarga del ZIP. Si el navegador pide permiso para descargar, acéptalo. Comprueba la carpeta Descargas de tu computadora.

Cuando termines, conserva el notebook en Drive y el ZIP en tu computadora. Los archivos de la sesión temporal de Colab pueden desaparecer al eliminarse el entorno.

## 5. Extraer el ZIP y reconocer los archivos

En Windows: botón derecho sobre el ZIP → **Extraer todo** → **Extraer**. En macOS: abre el ZIP. Entra a la carpeta extraída hasta ver `app.py` al mismo nivel que `requirements.txt`.

| Archivo o carpeta | Para qué sirve |
|---|---|
| `app.py` | Página de Streamlit. |
| `motor.py` | Valida entradas, lee el modelo y calcula la predicción. |
| `datos.py` | Genera las 600 filas y el diccionario de columnas. |
| `entrenar.py` | Entrena, evalúa, guarda el modelo y crea Excel y gráficas. |
| `api.py` | Servicio FastAPI; se prueba por separado. |
| `requirements.txt` | Herramientas y versiones para instalar. |
| `test_proyecto.py` | Pruebas de funcionamiento. |
| `artifacts/modelo.json` | Números aprendidos por el modelo. |
| `artifacts/metricas.json` | Resultados y metadatos de la evaluación. |
| `artifacts/base_ventas.csv` | Base que muestra la página. |
| `artifacts/Base_Ventas_600.xlsx` | Las 600 filas y diccionario, en Excel. |
| `artifacts/Informe_Resultados.xlsx` | Base, prueba, métricas y gráficos; tras ejecutar todo el notebook también monitoreo y observación. |
| `artifacts/01_historial.png`, `02_real_prediccion.png`, `03_errores.png` | Gráficas individuales. |
| `.streamlit/config.toml` | Colores oscuros azul y verde. |
| `.github/workflows/ci.yml` | Automatiza pruebas y construcción Docker. |
| `Dockerfile` | Instrucciones para construir el contenedor. |

No renombres archivos ni carpetas. El nombre `artifacts` debe conservarse. Las carpetas con punto inicial pueden estar ocultas; en Windows activa **Ver → Mostrar → Elementos ocultos** si hace falta.

## 6. Crear el repositorio en GitHub

1. Abre https://github.com/ e inicia sesión o crea una cuenta.
2. Presiona **+ → New repository**.
3. Nombre: `tienda-inteligente-sesion9`.
4. Para esta demostración con datos ficticios, elige **Public**. No agregues datos personales ni claves.
5. Marca **Add a README file** y presiona **Create repository**.
6. Dentro del repositorio usa **Add file → Upload files**.
7. Desde tu explorador arrastra los archivos de la raíz del proyecto y la carpeta `artifacts`. Arrastra también `.streamlit` y `.github` si tu navegador lo permite. No arrastres el ZIP ni la carpeta exterior completa.
8. Presiona **Commit changes** para guardar.
9. Revisa que aparezcan `app.py` y `requirements.txt` directamente en la portada del repositorio y que exista `artifacts`.

### Si no se subió la carpeta artifacts

Dentro del repositorio usa **Add file → Create new file**, escribe `artifacts/LEEME.txt`, añade una línea y guarda. Abre la carpeta `artifacts`, pulsa **Add file → Upload files** y sube todos los archivos que había dentro de `artifacts` en tu computadora. Así no cambias sus nombres ni los dejas en la raíz por accidente.

### Si no se subió la configuración de colores

1. Vuelve a la raíz del repositorio.
2. **Add file → Create new file**.
3. Nombre: `.streamlit/config.toml` (incluye el punto inicial y la diagonal).
4. Abre el archivo equivalente de la carpeta extraída con Bloc de notas o un editor de texto.
5. Copia su contenido al editor de GitHub y guarda con **Commit changes**.

La barra del nombre crea la carpeta. No uses Word para editar archivos Python, TOML o YAML.

## 7. Publicar la página en Streamlit

1. Abre https://share.streamlit.io/ .
2. Inicia sesión y vincula tu cuenta de GitHub, siguiendo la autorización mostrada.
3. Pulsa **Create app**.
4. Si pregunta si ya tienes una aplicación, elige **Yup, I have an app**.
5. **Repository:** selecciona `tu_usuario/tienda-inteligente-sesion9`.
6. **Branch:** escribe o selecciona `main`.
7. **Main file path:** escribe exactamente `app.py`.
8. En **Advanced settings**, selecciona **Python 3.12**. No necesitas introducir secretos para esta interfaz.
9. Guarda esos ajustes y pulsa **Deploy**.
10. Espera mientras se instalan las dependencias. No cierres el proceso porque tarde unos minutos.
11. Al terminar verás la tienda y una dirección que acaba en `.streamlit.app`. Esa es la dirección para compartir.

Esto publica una aplicación Streamlit que carga el modelo directamente. No has desplegado AWS ni la API FastAPI. El alojamiento Community Cloud dispone de modalidad gratuita con límites; no presupongas servicio ilimitado ni disponibilidad garantizada.

## 8. Probar la tienda con el grupo

### Prueba A. Una predicción

1. Abre **Hacer predicción**.
2. Elige una fecha de lunes a viernes.
3. Precio: **250**.
4. Promoción: **No**.
5. Venta anterior: **40**.
6. Promedio de los 7 días anteriores: **40**.
7. Presiona **Predecir ventas**.
8. Debe aparecer aproximadamente **38 unidades**. Si eliges sábado o domingo, la entrada cambia y el resultado también.

### Prueba B. Un escenario distinto

1. Mantén la misma fecha y los mismos números.
2. Cambia promoción a **Sí**.
3. Vuelve a presionar **Predecir ventas**.
4. Compara. La interfaz no vuelve a calcular hasta que envías el formulario.

### Prueba C. Un dato poco representado

1. Cambia el precio a **490** y vuelve a enviar.
2. Verás una advertencia: el valor cumple los límites generales de la aplicación, pero está fuera de los precios usados al entrenar (200–300).
3. Comenta por qué una aplicación que responde no necesariamente ofrece una estimación confiable fuera de su experiencia.

### Prueba D. Registrar una observación

1. Abre **Monitoreo**.
2. Selecciona la consulta que quieres completar.
3. Escribe la venta real o una cifra ficticia identificada como ejercicio.
4. Presiona **Guardar venta real**.
5. Revisa el error absoluto y descarga **mis consultas en Excel**.

El registro pertenece a esa sesión. Abrir otra sesión no muestra automáticamente lo que hizo otro estudiante. Las consultas no se envían a una base central ni reentrenan el modelo.

### Prueba E. Interpretar el informe

Abre **Histórico** y descarga el informe Excel. En `Base_600` están todos los datos, en `Prueba_120` las predicciones reservadas, en `Metricas` las medidas y en `Graficas` las imágenes incrustadas. Si utilizaste el ZIP recreado por el notebook completo también verás `Monitoreo_API` y `Observacion_clase`.

## 9. Activar las pruebas automáticas y Docker — demostración docente

Si `.github/workflows/ci.yml` no se subió:

1. En la raíz del repositorio elige **Add file → Create new file**.
2. Nombre: `.github/workflows/ci.yml`.
3. Copia el contenido del archivo equivalente incluido en el ZIP.
4. Guarda con **Commit changes**.
5. Verifica también que `Dockerfile`, `.streamlit/config.toml`, `test_proyecto.py`, los archivos Python y `artifacts` estén en sus lugares.
6. Abre la pestaña **Actions** del repositorio. Si solicita habilitar los flujos de tu propio repositorio, habilítalos.
7. Abre **Pruebas de la tienda**. Si no arrancó automáticamente, usa **Run workflow → main → Run workflow**.
8. Primero se ejecuta `probar`; si termina bien, se ejecuta `docker`.
9. Una marca verde significa que el trabajo terminó correctamente. Abre cada paso para leer su salida. Un fallo al descargar dependencias no es lo mismo que un fallo de una prueba.

La construcción Docker se hace en el ejecutor de GitHub, no dentro de Colab. El flujo construye la imagen para verificarla, pero no la publica en un registro ni la ejecuta en AWS. Revisa la disponibilidad y cuotas de Actions de tu cuenta.

### Actualización sencilla de la página

1. En GitHub abre `app.py` y presiona el lápiz de edición.
2. Cambia únicamente el texto visible `Tienda inteligente` por `Tienda del equipo 1`.
3. Al guardar, elige crear una **nueva rama**, por ejemplo `mejora-titulo`, y abrir una **pull request** hacia `main`.
4. Espera las pruebas de esa propuesta y revisa el cambio.
5. Si todo está bien, fusiona con **Merge pull request**.
6. Streamlit copiará los cambios de la rama `main` que está publicada.

**Distinción esencial:** el flujo incluido no bloquea por sí mismo una edición directa en `main`. Streamlit no espera automáticamente a que las pruebas terminen. Para practicar una revisión previa usamos una rama y fusión manual después del resultado verde. Exigir ese resultado como regla de rama depende de la configuración y plan del repositorio.

La revisión es CI; la actualización automática de Streamlit después de integrar el cambio ilustra despliegue continuo de la aplicación. No se reentrena el modelo, no se publica una API externa ni se vuelve automáticamente a una versión anterior si algo falla.

## 10. Docker en una computadora — opcional

Solo para quien ya tenga Docker instalado. En una terminal situada en la raíz del proyecto:

```bash
docker build -t tienda-sesion9 .
docker run --rm -p 8501:8501 tienda-sesion9
```

Abre http://localhost:8501 . Mantén abierta la terminal. Al terminar usa Ctrl+C para detener el contenedor. No necesitas hacerlo para publicar en Streamlit Community Cloud.

## 11. AWS y escalabilidad — ampliación conceptual

La versión publicada de clase usa Streamlit Community Cloud, no AWS. Para trasladar el mismo contenedor a AWS se puede almacenar la imagen en Amazon ECR y ejecutarla mediante Amazon ECS con Fargate. Requiere cuenta, permisos, configuración de red y presupuesto; no forma parte de la ruta básica.

En una demostración docente se explicarían estas decisiones:

1. Guardar la imagen del contenedor en ECR.
2. Definir un servicio ECS/Fargate con CPU y memoria.
3. Configurar el puerto 8501 para Streamlit y su verificación de salud `/_stcore/health`; si se despliega FastAPI, usar 8000 y `/salud` y configurar credenciales fuera del código.
4. Configurar el acceso HTTPS mediante los componentes de red correspondientes.
5. Revisar logs, tiempos, errores y uso de recursos.
6. Definir mínimo y máximo de instancias y condiciones de escalado, con límites de gasto.

Agregar réplicas no crea un registro central ni conserva automáticamente las sesiones. Antes de convertir este prototipo en un servicio multiusuario real habría que diseñar identidad, almacenamiento compartido, límites de solicitudes y seguimiento de modelos. Una prueba de 30 solicitudes secuenciales no sustituye una evaluación de concurrencia.

## 12. Relación con los ocho temas

| Tema | Evidencia concreta | Alcance |
|---|---|---|
| FastAPI | `/salud`, `/predecir`, claves, validación y códigos de respuesta. | Se ejecuta y prueba dentro del notebook. |
| Streamlit | Formulario, resultado, histórico, registro y descargas. | Se publica una página real. |
| Docker | Dockerfile y trabajo `docker` del flujo. | Se entrega el archivo; se construye al activar Actions, o localmente con Docker. |
| AWS y cloud computing | Diferencia entre Colab, Community Cloud y ECS/Fargate. | Community Cloud real; AWS como ampliación docente. |
| Integración en producción | Streamlit reutiliza el modelo guardado. | Prototipo publicado, sin prometer condiciones empresariales. |
| Monitoreo | Latencia y estados API; comparación con ventas reales en cada sesión. | Ejercicio local/de sesión, sin registro central. |
| CI/CD | Pruebas en Actions, propuesta de cambio y actualización de Streamlit. | Funciona al configurar el repositorio; integración revisada manualmente. |
| Seguridad y escalabilidad | Validación, clave API fuera del archivo, intervalos observados y discusión de réplicas. | Seguridad básica demostrada; escalabilidad tratada conceptualmente. |

## 13. Problemas frecuentes

| Qué ocurre | Qué hacer |
|---|---|
| Veo 10 filas, no 600. | Revisa el mensaje de cantidad total y abre el Excel; se mostró solo una vista inicial. |
| `ModuleNotFoundError`. | Ejecuta la celda 2 y después la 3. En Streamlit verifica `requirements.txt` en la raíz. |
| Colab pide reiniciar después de instalar. | Reinicia y continúa desde la celda 3. Si eliminaste el entorno completo, comienza desde la 1. |
| No aparece `modelo.json`. | Ejecuta la celda 5; en GitHub sube también `artifacts`. |
| La página dice que faltan archivos. | Comprueba `artifacts/modelo.json`, `metricas.json`, `base_ventas.csv` y los dos Excel. |
| El repositorio muestra una carpeta exterior y dentro está app.py. | Muévelo a la raíz o usa la ruta completa como archivo principal. Para seguir esta guía, utiliza la raíz. |
| La interfaz no cambia al modificar un campo. | Pulsa de nuevo `Predecir ventas`; los campos están dentro de un formulario. |
| Obtengo 401 o 422 en la celda 9. | Es correcto en las pruebas de clave ausente y precio negativo; compara cada fila con su código esperado. |
| No veo mis consultas en otro navegador. | Es otro registro de sesión. Descarga el Excel antes de cerrar. |
| Cambié el título y el modelo sigue dando lo mismo. | Cambiar el diseño no cambia los parámetros aprendidos. |
| Edité Base_Ventas_600.xlsx, pero la página no aprendió esos datos. | La página no reentrena. Hay que adaptar la carga de datos en entrenamiento, evaluar y publicar un modelo nuevo. Esta práctica genera su propia base. |
| GitHub no ejecuta Actions. | Revisa la ruta `.github/workflows/ci.yml`, la rama `main`, la habilitación y permisos del repositorio. |
| Docker falla en COPY de .streamlit. | Crea `.streamlit/config.toml` tal como se indica. |

## 14. Producto y preguntas para cerrar la actividad

Cada equipo entrega: URL de la página, notebook, informe Excel, captura de una consulta válida, ejemplo de una entrada rechazada en la API y un párrafo que distinga error de predicción de error técnico.

Preguntas: ¿qué ocurre si la aplicación responde rápido pero se equivoca mucho?, ¿por qué no bastaría con agregar servidores?, ¿cómo sabemos qué versión produjo una estimación?, ¿qué deberíamos revisar antes de actualizar el modelo?

### Distribución sugerida para 4 horas

| Tiempo | Actividad |
|---|---|
| 0–20 min | Recuperar conceptos y abrir el notebook. |
| 20–75 min | Datos, entrenamiento, evaluación y modelo guardado. |
| 75–110 min | API, validación, autorización y monitoreo. |
| 110–120 min | Pausa. |
| 120–175 min | Subir archivos y publicar Streamlit. |
| 175–210 min | Probar la página y descargar consultas. |
| 210–235 min | Demostración de Actions, Docker y discusión AWS. |
| 235–240 min | Evidencias y cierre. |

## 15. Referencias

- Kreuzberger, D., Kühl, N., & Hirschl, S. (2023). Machine Learning Operations (MLOps): Overview, Definition, and Architecture. *IEEE Access, 11*, 31866–31879. https://doi.org/10.1109/ACCESS.2023.3262138
- FastAPI. Testing. https://fastapi.tiangolo.com/tutorial/testing/
- FastAPI. FastAPI in Containers—Docker. https://fastapi.tiangolo.com/deployment/docker/
- Streamlit. Deploy your app on Community Cloud. https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
- Streamlit. Edit your app. https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/edit-your-app
- Streamlit. App testing. https://docs.streamlit.io/develop/api-reference/app-testing
- GitHub. Quickstart for GitHub Actions. https://docs.github.com/en/actions/get-started/quickstart
- Google. Colaboratory FAQ. https://research.google.com/colaboratory/faq.html
- AWS. Architect for AWS Fargate for Amazon ECS. https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html

Preparado y verificado en Python 3.12. Las interfaces de los servicios pueden cambiar; los nombres de los archivos y las rutas del proyecto se deben conservar.
