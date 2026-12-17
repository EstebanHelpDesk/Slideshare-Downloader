# Herramienta de descarga de SlideShare v2.0 (traducción al español)

> **Origen:** este repositorio es un fork de
> [Leonardo-Classroom/Slideshare-downloader](https://github.com/Leonardo-Classroom/Slideshare-downloader).
> Todo el mérito del código original es de sus autores.
>
> **Cambios en este fork:**
> - Traducción al español de comentarios, docstrings, mensajes en pantalla, ayuda de la línea de comandos y este README (el original estaba en chino tradicional).
> - Las columnas del CSV pasan a llamarse `Número`, `Título` y `Enlace` (antes `編號`, `標題`, `連結`). Los CSV generados con la versión original no son compatibles con esta.
> - Seguridad: se quitó la opción `--no-sandbox` al iniciar Chrome/Edge, que desactivaba el aislamiento de seguridad del navegador y no hace falta en Windows ni macOS.
> - Se eliminaron del repositorio los archivos compilados `__pycache__/*.pyc` y se añadió un `.gitignore`.
> - Se quitaron las referencias a archivos que no existen en el repositorio (`WORKFLOW_GUIDE.md`, `test_csv_numbering.py`).
> - Nueva interfaz gráfica `gui.py`: descarga una presentación a partir de su URL (imágenes + texto en `.txt`), sin Chrome ni Selenium.
>
> Los scripts originales (`1_get_urls.py`, `2_download_slide.py`) funcionan igual que en el proyecto original.

Herramienta completa y modular para descargar presentaciones del sitio SlideShare. Usa un flujo de trabajo de dos pasos pensado para ser eficiente, fiable y fácil de seguir.

## 🎯 Resumen del proyecto

### Flujo de trabajo principal
```
Paso 1: extraer URLs           Paso 2: descargar presentaciones
┌─────────────────┐      ┌─────────────────┐
│  1_get_urls.py  │ ───► │ 2_download_slide│
│                 │ CSV  │      .py        │
│ Extrae la lista │      │ Descarga las    │
│ de URLs de      │      │ imágenes de las │
│ SlideShare      │      │ diapositivas    │
└─────────────────┘      └─────────────────┘
```

### Características principales
- **🔍 Extracción inteligente**: más de 40 categorías y 3 tipos de sección
- **📥 Descarga eficiente**: conversión automática de formato de imagen y nombres de archivo inteligentes
- **⚡ Procesamiento en paralelo**: varias ventanas para extraer y varios hilos para descargar
- **📁 Organización**: directorios con marca de tiempo y prefijos numéricos según el CSV
- **🔄 Parámetros unificados**: los dos pasos usan el mismo sistema de parámetros
- **🛡️ Fiabilidad**: reintentos inteligentes y manejo de errores completo

### Novedades (v2.0)
- **✨ Parámetros unificados**: los nombres y la lógica de los parámetros son iguales en ambos pasos
- **📊 Prefijo numérico del CSV**: las carpetas de presentaciones descargadas llevan el número correspondiente
- **📂 Directorios con marca de tiempo**: los resultados se guardan en la carpeta con marca de tiempo correspondiente
- **🎯 Rutas inteligentes**: la estructura de salida se deduce automáticamente de la ruta del CSV

## 📁 Estructura del proyecto

```
slideshare_downloader/
├── 1_get_urls.py              # Paso 1: extraer URLs de SlideShare
├── 2_download_slide.py        # Paso 2: descargar imágenes de presentaciones
├── gui.py                     # 🖥️ Interfaz gráfica: descargar una presentación por URL (añadida en este fork)
├── quick_start.py             # 🚀 Script de inicio rápido
├── examples.py                # 📚 Script con ejemplos de uso detallados
├── slideshare_scraper/        # Paquete principal de extracción de URLs
│   ├── __init__.py           # Inicialización del módulo
│   ├── constants.py          # Definición de constantes
│   ├── scraper.py            # Clase principal del extractor
│   ├── downloader.py         # Descargador de presentaciones
│   ├── parallel.py           # Procesamiento en paralelo
│   ├── utils.py              # Funciones auxiliares
│   └── cli.py                # Interfaz de línea de comandos
├── slide_downloader/          # Paquete principal de descarga de presentaciones
│   ├── __init__.py           # Inicialización del paquete
│   ├── __main__.py           # Punto de entrada del módulo
│   ├── cli.py                # Interfaz de línea de comandos
│   ├── validator.py          # Validación de parámetros
│   ├── downloader.py         # Lógica de descarga
│   └── processor.py          # Procesamiento de resultados
├── config.py                 # Archivo de configuración del extractor
├── requirements.txt          # Lista de dependencias
└── README.md                 # Instrucciones de uso
```

## 🛠️ Requisitos de instalación

### Requisitos del sistema
- Python 3.8+
- Navegador Chrome o Edge

### Instalar dependencias
```bash
pip install -r requirements.txt
```

## 🚀 Inicio rápido

### Opción 0: descargar una presentación con la interfaz gráfica (la más cómoda)
```bash
python gui.py
```
Asistente guiado en tres pasos:
1. Pegue la URL de la presentación (p. ej. `https://es.slideshare.net/slideshow/nombre/123456`) y pulse **Analizar**: muestra el título y el número de diapositivas.
2. Elija la carpeta donde guardar. Dentro se crea una subcarpeta con el nombre de la presentación.
3. Pulse **Descargar**.

Resultado:
- Todas las diapositivas como imágenes JPG en la máxima resolución disponible (`001.jpg`, `002.jpg`, …).
- Un archivo `.txt` con el texto de cada diapositiva (el texto alternativo de las imágenes), en orden.

Notas:
- No usa Chrome ni Selenium; solo necesita Python y, para guardar en JPG, Pillow (`pip install Pillow`). Sin Pillow, las imágenes se guardan en su formato original (WebP).
- Descarga de 2 en 2 con una pausa aleatoria de 0,5 a 1,5 segundos tras cada imagen, para no saturar el servidor.
- Si se cancela o falla alguna imagen, al volver a pulsar **Descargar** continúa donde quedó.

### Opción 1: usar el script de inicio rápido
```bash
python quick_start.py
```
Este script interactivo le guía en toda la configuración y ejecución, incluyendo:
- ✅ Comprobación de requisitos del sistema
- ✅ Instalación automática de dependencias
- ✅ Configuración interactiva de parámetros
- ✅ Ejecución del flujo de trabajo completo
- ✅ Presentación de resultados

### Opción 2: ver los ejemplos detallados
```bash
python examples.py
```
Este script contiene ejemplos completos de distintos escenarios:
- ✅ Flujo de trabajo básico
- ✅ Flujo de trabajo en paralelo
- ✅ Extracción a fondo de una categoría
- ✅ Descarga desde un archivo CSV
- ✅ Consulta de la ayuda y opciones disponibles

### Opción 3: ejecución manual (usuarios avanzados)
Siga leyendo las instrucciones detalladas a continuación.

## 🔄 Flujo de trabajo detallado

La herramienta usa un flujo de trabajo claro de dos pasos, pensado para ser eficiente, fiable y fácil de seguir:

### 📋 Diagrama del flujo de trabajo
```
Paso 1: extraer URLs                  Paso 2: descargar presentaciones
┌─────────────────┐                ┌─────────────────┐
│  1_get_urls.py  │                │ 2_download_slide│
│                 │                │      .py        │
│ ┌─────────────┐ │  archivo CSV   │ ┌─────────────┐ │
│ │ Extraer del │ │ ────────────► │ │ Leer el     │ │
│ │ sitio       │ │                │ │ archivo CSV │ │
│ │ SlideShare  │ │                │ │             │ │
│ │ URLs y      │ │                │ │ Descargar   │ │
│ │ títulos     │ │                │ │ imágenes    │ │
│ └─────────────┘ │                │ └─────────────┘ │
└─────────────────┘                └─────────────────┘
        │                                   │
        ▼                                   ▼
   output_url/                         output_files/
   directorio_con_fecha/               directorio_con_fecha/
   ├── *.csv                          ├── nombre_del_CSV/
   └── scrape_info.json               │   ├── 001_presentacion1/
                                      │   │   ├── imagen1.jpg
                                      │   │   └── imagen2.jpg
                                      │   └── 002_presentacion2/
                                      │       ├── imagen1.jpg
                                      │       └── imagen2.jpg
                                      └── ...
```

### 🔍 Paso 1: extraer URLs (`1_get_urls.py`)
**Objetivo**: extraer de SlideShare los enlaces (URL) y títulos de las presentaciones
**Entrada**: parámetros como categoría, tipo de sección y cantidad
**Salida**: archivo CSV con la información de las presentaciones y archivo JSON con metadatos
**Paquete principal**: `slideshare_scraper`

**Proceso de ejecución**:
1. **Inicializar el navegador**: configura Chrome/Edge según los parámetros
2. **Abrir la página objetivo**: navega a la página de SlideShare de la categoría indicada
3. **Localizar la sección**: busca la sección indicada (Featured, Popular, New)
4. **Cargar más contenido**: pulsa "Show More" para cargar más elementos
5. **Extraer los datos**: analiza el HTML para obtener títulos y URLs
6. **Guardar los resultados**: guarda los datos en un CSV y los metadatos en un JSON

### 📥 Paso 2: descargar presentaciones (`2_download_slide.py`)
**Objetivo**: leer el CSV generado en el paso 1 y descargar todas las imágenes de cada presentación
**Entrada**: ruta del archivo CSV o directorio con marca de tiempo
**Salida**: imágenes organizadas por presentación
**Paquete principal**: `slide_downloader`

**Proceso de ejecución**:
1. **Leer el CSV**: analiza la lista de presentaciones generada en el paso 1
2. **Inicializar el descargador**: configura el navegador y los parámetros de descarga
3. **Visitar cada URL**: abre la página de cada presentación
4. **Extraer los enlaces de imagen**: analiza la página para encontrar todas las diapositivas
5. **Descargar las imágenes**: las descarga y convierte de formato (WebP → JPEG)
6. **Organizar los archivos**: crea una carpeta por título de presentación y nombra los archivos

---

## 📖 Uso

### 🔍 Paso 1: extraer URLs

```bash
# Configuración predeterminada (business, featured, 100 elementos)
python 1_get_urls.py

# Extraer una categoría y sección específicas
python 1_get_urls.py -c technology -s popular -n 50

# Usar modo sin interfaz (headless)
python 1_get_urls.py -c business -s featured -n 100 --headless
```

#### Extracción de URLs en paralelo

```bash
# Extraer en paralelo la sección featured de todas las categorías
python 1_get_urls.py -c all -s featured -n 50 -p 10 --headless

# Extraer en paralelo todas las secciones de una categoría
python 1_get_urls.py -c business -s all -n 30 -p 3

# Extracción en paralelo a gran escala
python 1_get_urls.py -c all -s all -n 20 -p 5 --headless
```

#### Ver opciones disponibles

```bash
# Listar todas las categorías soportadas
python 1_get_urls.py --list-categories

# Listar todos los tipos de sección soportados
python 1_get_urls.py --list-sections

# Ver la ayuda completa
python 1_get_urls.py --help
```

### 📥 Paso 2: descargar imágenes de presentaciones

```bash
# Descargar desde un directorio con marca de tiempo (forma recomendada)
python 2_download_slide.py --folder "2025-06-23_02-34-27_category=business_section=featured_num=3_headless"

# Descargar una categoría y sección específicas desde un directorio
python 2_download_slide.py --folder "2025-06-23_01-13-35_category=all_section=all_num=100_window=30" --category technology --section featured

# Descargar desde un único archivo CSV
python 2_download_slide.py --csv-file output_url/2025-06-23_01-13-35_category=all_section=all_num=100_window=30/Business_Featured.csv

# Descargar desde el directorio más reciente de output_url
python 2_download_slide.py --from-latest

# Descargar presentaciones de una categoría específica
python 2_download_slide.py --from-latest -c business

# Descargar presentaciones de un tipo de sección específico
python 2_download_slide.py --from-latest -s featured

# Descargar en modo sin interfaz
python 2_download_slide.py --folder "folder_name" --headless -d 2

# Descargar en paralelo con varios hilos (3 hilos de trabajo)
python 2_download_slide.py --folder "folder_name" -p 3

# Combinado: varios hilos + modo sin interfaz + intervalo personalizado
python 2_download_slide.py --folder "folder_name" -p 2 --headless -d 0.5
```

### 🔄 Ejemplos de flujo de trabajo completo

```bash
# Ejemplo 1: flujo básico
# Paso 1: extraer URLs de la sección featured de business (50 elementos)
python 1_get_urls.py -c business -s featured -n 50 --headless

# Paso 2: descargar las presentaciones recién extraídas
python 2_download_slide.py --from-latest --category business --section featured

# Ejemplo 2: flujo en paralelo a gran escala
# Paso 1: extraer en paralelo todas las secciones de todas las categorías (20 cada una, 5 ventanas)
python 1_get_urls.py -c all -s all -n 20 -p 5 --headless

# Paso 2: descargar en paralelo todas las presentaciones (3 hilos de trabajo)
python 2_download_slide.py --from-latest -p 3

# Ejemplo 3: flujo para una categoría específica
# Paso 1: extraer URLs de la sección popular de technology
python 1_get_urls.py -c technology -s popular -n 30

# Paso 2: descargar esa categoría con el navegador visible (modo predeterminado) para supervisar
python 2_download_slide.py --from-latest -c technology -s popular
```

## ⚙️ Parámetros

| Parámetro | Abreviatura | Predeterminado | Descripción |
|------|------|--------|------|
| `--category` | `-c` | `business` | Categoría a extraer; use `all` para todas |
| `--section` | `-s` | `featured` | Tipo de sección: `featured`, `popular`, `new`, `all` |
| `--num` | `-n` | `100` | Cantidad a extraer por tarea |
| `--headless` | - | `False` | Modo sin interfaz (no muestra la ventana del navegador) |
| `--parallel` | `-p` | `10` | Número de ventanas en paralelo (solo modo en paralelo) |
| `--list-categories` | - | - | Lista todas las categorías soportadas |
| `--list-sections` | - | - | Lista todos los tipos de sección soportados |

### Parámetros de descarga de presentaciones

| Parámetro | Abreviatura | Predeterminado | Descripción |
|------|------|--------|------|
| `--folder` | - | - | Nombre del directorio con marca de tiempo (forma recomendada) |
| `--csv-file` | - | - | Ruta de un único archivo CSV |
| `--from-latest` | - | - | Descargar desde el directorio más reciente de output_url |
| `--category` | `-c` | - | Filtro de categoría (con --folder o --from-latest) |
| `--section` | `-s` | - | Filtro de sección (con --folder o --from-latest) |
| `--output-dir` | `-o` | `output_files` | Directorio de salida |
| `--headless` | - | `False` | Modo sin interfaz |
| `--delay` | `-d` | `1.0` | Intervalo entre descargas (segundos) |
| `--max-retries` | `-r` | `3` | Número máximo de reintentos |
| `--parallel` | `-p` | `1` | Número de hilos de trabajo en paralelo |

## 📂 Formato de salida

### Estructura de archivos
```
output_url/                    # Resultado de la recolección de URLs
└── 2025-06-23_12-30-45_category=business_section=featured_num=100_headless/
    ├── Business_Featured.csv
    └── scrape_info.json

output_files/                  # Imágenes de presentaciones descargadas
└── 2025-06-23_12-30-45_category=business_section=featured_num=100_headless/
    └── Business_Featured/
        ├── 001_The AI Rush/
        │   ├── The AI Rush_001.jpg
        │   ├── The AI Rush_002.jpg
        │   └── ... (32 diapositivas)
        ├── 002_APIdays Paris 2019 - Innovation @ scale/
        │   ├── APIdays Paris 2019 - Innovation @ scale_001.jpg
        │   ├── APIdays Paris 2019 - Innovation @ scale_002.jpg
        │   └── ... (28 diapositivas)
        └── 003_2017 holiday survey_ An annual analysis/
            ├── 2017 holiday survey_ An annual analysis_001.jpg
            ├── 2017 holiday survey_ An annual analysis_002.jpg
            └── ... (40 diapositivas)
```

### Características de la estructura
- **Directorio con marca de tiempo**: corresponde a la fecha y parámetros de la extracción de URLs
- **Subdirectorio del CSV**: corresponde a cada archivo CSV (p. ej. Business_Featured)
- **Prefijo numérico**: las carpetas de presentaciones llevan un número de tres cifras (001_, 002_, 003_)
- **Imágenes**: diapositivas numeradas en orden

### Formato del archivo CSV
| Columna | Descripción |
|------|------|
| Número | Número de orden |
| Título | Título de la presentación |
| Enlace | Enlace de la presentación |

### Archivo JSON de información
```json
{
  "timestamp": "2025-06-23T12:30:45",
  "parameters": {
    "category": "business",
    "section": "featured",
    "num": 100,
    "headless": true
  },
  "results": {
    "total_tasks": 1,
    "successful_tasks": 1,
    "failed_tasks": 0,
    "total_data": 100,
    "execution_time": 45.2,
    "files": ["Business_Featured.csv"]
  },
  "system_info": {
    "python_version": "3.10.15",
    "platform": "nt",
    "browser": "Edge/Chrome"
  }
}
```

## 🎯 Categorías soportadas

### Negocios
- `business` - Negocios
- `marketing` - Marketing
- `leadership-management` - Liderazgo y gestión
- `recruiting-hr` - Reclutamiento y recursos humanos
- `retail` - Comercio minorista
- `sales` - Ventas
- `services` - Servicios
- `small-business-entrepreneurship` - Pequeñas empresas y emprendimiento
- `economy-finance` - Economía y finanzas
- `data-analytics` - Análisis de datos
- `investor-relations` - Relaciones con inversores

### Tecnología
- `technology` - Tecnología
- `mobile` - Dispositivos móviles
- `software` - Software
- `engineering` - Ingeniería
- `internet` - Internet
- `devices-hardware` - Dispositivos y hardware

### Creatividad
- `design` - Diseño
- `art-photos` - Arte y fotografía
- `presentations-public-speaking` - Presentaciones y oratoria
- `entertainment-humor` - Entretenimiento y humor

### Sociedad
- `social-media` - Redes sociales
- `education` - Educación
- `career` - Carrera profesional
- `healthcare` - Atención sanitaria
- `health-medicine` - Salud y medicina
- `government-nonprofit` - Gobierno y organizaciones sin fines de lucro
- `law` - Derecho
- `news-politics` - Noticias y política

### Estilo de vida
- `lifestyle` - Estilo de vida
- `food` - Comida
- `travel` - Viajes
- `sports` - Deportes
- `automotive` - Automoción
- `environment` - Medio ambiente
- `science` - Ciencia
- `spiritual` - Espiritualidad
- `self-improvement` - Superación personal
- `real-estate` - Bienes raíces

## 🔧 Configuración avanzada

### Archivo de configuración (config.py)
El programa usa `config.py` para la configuración detallada, que incluye:
- Configuración del navegador
- Selectores CSS
- Tiempos máximos de espera
- Formato de archivos
- Configuración del log

### Entornos
Soporta tres modos de entorno:
- `development` - desarrollo (predeterminado)
- `production` - producción
- `testing` - pruebas

## 🚨 Advertencias

### Limitaciones de uso
- Respete los términos de uso de SlideShare
- Se recomienda hacer extracciones grandes fuera de las horas pico
- Use tiempos de espera adecuados para no sobrecargar el servidor

### Recomendaciones de rendimiento
- No se recomiendan más de 10 ventanas en paralelo
- Use el modo sin interfaz para extracciones grandes
- Limpie periódicamente los directorios de salida para no ocupar demasiado disco

### Solución de problemas
- Si hay problemas con WebDriver, compruebe la versión del navegador
- Los problemas de red pueden causar fallos en la extracción; se recomienda reintentar
- Si hay problemas de permisos, compruebe los permisos de escritura del directorio de salida

## 🎯 Escenarios de uso y buenas prácticas

### Escenario 1: prueba a pequeña escala
```bash
# Paso 1: extraer pocos datos para probar
python 1_get_urls.py -c business -s featured -n 10

# Paso 2: descargar los datos de prueba con el navegador visible (modo predeterminado)
python 2_download_slide.py --from-latest
```

### Escenario 2: recolección a escala media
```bash
# Paso 1: extraer datos de una categoría específica
python 1_get_urls.py -c technology -s popular -n 50 --headless

# Paso 2: descargar en paralelo para ganar velocidad
python 2_download_slide.py --from-latest -p 2
```

### Escenario 3: recolección a gran escala
```bash
# Paso 1: extraer varias categorías en paralelo
python 1_get_urls.py -c all -s all -n 20 -p 5 --headless

# Paso 2: descarga con alto paralelismo
python 2_download_slide.py --from-latest -p 3 -d 0.5
```

## ⚡ Recomendaciones de optimización

### Fase de extracción de URLs
- **Paralelismo**: use el parámetro `-p`; se recomienda no superar 10
- **Modo sin interfaz**: use `--headless` en extracciones grandes para mayor eficiencia
- **Cantidad adecuada**: se recomienda no superar 100 elementos por tarea para evitar ejecuciones demasiado largas

### Fase de descarga de presentaciones
- **Hilos en paralelo**: use el parámetro `-p`; se recomiendan 2-3
- **Intervalo de descarga**: use `-d` para controlar la frecuencia de peticiones y evitar bloqueos
- **Por lotes**: para muchas presentaciones, descargue por lotes para evitar quedarse sin memoria

## 📊 Supervisión y seguimiento

### Supervisión del progreso
- Ambos pasos muestran el progreso en tiempo real
- Log detallado de todas las operaciones
- Registro completo de errores y reintentos

### Verificación de resultados
- Revise `scrape_info.json` para confirmar el resultado de la extracción
- Cuente las imágenes descargadas y el tamaño de los archivos
- Verifique la integridad y el formato de los archivos

### Consejos de depuración
```bash
# Usar el navegador visible para observar la ejecución
python 1_get_urls.py -c business -s featured -n 5
python 2_download_slide.py --from-latest

# Revisar los archivos de log (Linux/macOS)
tail -f slideshare_scraper.log
tail -f slideshare_downloader.log

# Revisar los archivos de log (Windows PowerShell)
Get-Content slideshare_scraper.log -Wait
Get-Content slideshare_downloader.log -Wait
```

## 📝 Historial de cambios

### Fork en español
- 🌐 Traducción completa al español
- 🛡️ Se quitó `--no-sandbox` de las opciones del navegador
- 🧹 Se eliminaron los `.pyc` del repositorio y se añadió `.gitignore`
- 🖥️ Nueva interfaz gráfica (`gui.py`) para descargar una presentación por URL, con su texto en `.txt`

### v2.0.0 (2025-06-23) - Actualización mayor (original)
- 🎉 **Refactorización completa**: arquitectura modular con responsabilidades separadas
- ✨ **Parámetros unificados**: ambos pasos usan el mismo sistema de parámetros
- 📊 **Prefijo numérico del CSV**: las carpetas de presentaciones descargadas llevan el número correspondiente
- 📂 **Directorios con marca de tiempo**: los resultados se guardan en la carpeta con marca de tiempo correspondiente
- 🎯 **Rutas inteligentes**: la estructura de salida se deduce de la ruta del CSV
- ⚡ **Mejor rendimiento**: procesamiento en paralelo y gestión de WebDriver optimizados
- 🔧 **Manejo de errores**: reintentos y recuperación de errores mejorados
- 📚 **Documentación completa**: todas las instrucciones integradas en un único README.md

#### Detalle de las novedades
- **Sistema de parámetros unificado**:
  - Parámetros comunes: `-c`, `-s`, `-o`, `--headless`, `-p`
  - Abreviaturas: todos los parámetros habituales tienen abreviatura
  - Lógica coherente: el modo del navegador siempre se controla con `--headless`

- **Gestión inteligente de directorios**:
  - Estructura de tres niveles: `output_files/directorio_con_fecha/nombre_del_CSV/numero_titulo/`
  - Prefijo numérico automático: `001_`, `002_`, `003_` según el orden del CSV
  - Rutas deducidas automáticamente a partir de la ruta del CSV

- **Mejor experiencia de usuario**:
  - Script interactivo de inicio rápido
  - Abundantes ejemplos de uso
  - Supervisión del progreso y log detallados

### v1.x.x
- Funciones básicas de extracción
- Procesamiento en paralelo simple
- Manejo de errores básico

## 🤝 Contribuciones

¡Se agradecen los Issues y Pull Requests para mejorar el proyecto! Para mejoras del código base, considere contribuir también al [repositorio original](https://github.com/Leonardo-Classroom/Slideshare-downloader).

## 📄 Licencia

Licencia MIT; ver el archivo [LICENSE](LICENSE). El proyecto original indica en su README que se distribuye bajo la licencia MIT, y este fork conserva el aviso de copyright de sus autores.

## 📞 Soporte y ayuda

### Obtener ayuda
- **Ver la ayuda**: `python 1_get_urls.py --help` o `python 2_download_slide.py --help`
- **Inicio rápido**: `python quick_start.py` (recomendado para empezar)
- **Ver ejemplos**: `python examples.py`

### Preguntas frecuentes
- **Instalar dependencias**: `pip install -r requirements.txt`
- **Versión del navegador**: asegúrese de tener Chrome/Edge actualizado
- **Conexión**: asegúrese de poder acceder al sitio de SlideShare
- **Permisos**: asegúrese de tener permiso de escritura en el directorio de salida

## 🎉 Resumen

Este diseño de flujo de trabajo en dos pasos garantiza:
- **Fiabilidad**: cada paso se ejecuta por separado y puede reintentarse de forma independiente
- **Trazabilidad**: logs y metadatos completos
- **Escalabilidad**: desde pruebas pequeñas hasta producción a gran escala
- **Mantenibilidad**: responsabilidades claras y diseño modular
- **Facilidad de uso**: parámetros unificados y abundantes ejemplos

---

**Herramienta de descarga de SlideShare v2.0** - ¡Recolectar presentaciones de forma simple y eficiente! 🚀
