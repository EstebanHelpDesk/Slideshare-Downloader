#!/usr/bin/env python3
"""
Archivo de configuración del extractor de SlideShare
Contiene todos los parámetros ajustables
"""

# Configuración de extracción
DEFAULT_DOWNLOAD_NUM = 100  # Cantidad predeterminada a extraer
DEFAULT_HEADLESS = False    # Si se usa modo sin interfaz (headless) por defecto
DEFAULT_DELAY = 3          # Tiempo de espera tras pulsar "Show More" (segundos)

# Configuración del navegador
BROWSER_SETTINGS = {
    "window_size": "1920,1080",
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "timeout": 10,  # Tiempo máximo de espera de WebDriverWait
    "page_load_timeout": 30,  # Tiempo máximo de carga de página
}

# Opciones de Chrome
CHROME_OPTIONS = [
    # Nota: se eliminó "--no-sandbox" (del original) para no desactivar el aislamiento de seguridad de Chrome.
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--disable-blink-features=AutomationControlled",
    "--disable-extensions",
    "--disable-plugins",
    "--disable-images",  # No cargar imágenes para mayor velocidad
    "--disable-javascript",  # Se puede desactivar si no se necesita JS
]

# Selectores CSS
SELECTORS = {
    "section": "section",
    "section_title": "h2",
    "slideshow_card": ".SlideshowCard_root__pD8t4",
    "slideshow_link": "a.SlideshowCardLink_root__p8KI7",
    "slideshow_title": ".slideshow-title",
    "show_more_button": "button.ShowMoreButton_root__oAN_0",
    "slideshow_author": ".slideshow-author",
    "slideshow_stats": ".slideshow-stats",
}

# Configuración de archivos
FILE_SETTINGS = {
    "csv_encoding": "utf-8-sig",  # Codificación del archivo CSV
    "csv_delimiter": ",",         # Separador del CSV
    "output_directory": "./output_url",  # Directorio de salida de URLs
}

# Configuración de reintentos
RETRY_SETTINGS = {
    "max_retries": 3,           # Número máximo de reintentos
    "retry_delay": 5,           # Intervalo entre reintentos (segundos)
    "element_wait_time": 10,    # Tiempo de espera para que aparezca un elemento
}

# Configuración del registro (log)
LOGGING_SETTINGS = {
    "level": "INFO",            # Nivel de log
    "format": "%(asctime)s - %(levelname)s - %(message)s",
    "file": "slideshare_scraper.log",
}

# Configuración relacionada con el sitio web
SITE_SETTINGS = {
    "base_url": "https://www.slideshare.net/",
    "featured_pattern": r"Featured in (.+)",  # Expresión regular para extraer el nombre de la categoría
    "max_scroll_attempts": 5,   # Número máximo de intentos de desplazamiento
}

# Configuración de validación de datos
VALIDATION_SETTINGS = {
    "min_title_length": 5,      # Longitud mínima del título
    "max_title_length": 200,    # Longitud máxima del título
    "required_url_parts": ["slideshare.net"],  # Partes que la URL debe contener
}

# Configuración de rendimiento
PERFORMANCE_SETTINGS = {
    "batch_size": 20,           # Tamaño de lote
    "memory_limit_mb": 512,     # Límite de memoria (MB)
    "max_concurrent_requests": 1,  # Máximo de solicitudes concurrentes
}

# Configuración de desarrollo/depuración
DEBUG_SETTINGS = {
    "save_screenshots": False,   # Si se guardan capturas de pantalla
    "screenshot_dir": "./screenshots",
    "verbose_logging": False,    # Log detallado
    "save_page_source": False,   # Si se guarda el código fuente de la página
}

# Lista de URLs predeterminadas
DEFAULT_URLS = [
    "https://www.slideshare.net/",
    # Se pueden añadir otras URLs de SlideShare predeterminadas
]

# Configuración de formatos de salida
OUTPUT_FORMATS = {
    "csv": {
        "enabled": True,
        "fields": ["Número", "Título", "Enlace"],
    },
    "json": {
        "enabled": False,
        "indent": 2,
    },
    "excel": {
        "enabled": False,
        "sheet_name": "SlideShare_Data",
    }
}

# Configuración de proxy (si se necesita)
PROXY_SETTINGS = {
    "enabled": False,
    "http_proxy": None,
    "https_proxy": None,
    "proxy_auth": None,
}

# Configuración de manejo de errores
ERROR_HANDLING = {
    "continue_on_error": True,   # Si se continúa al encontrar un error
    "save_error_log": True,      # Si se guarda el log de errores
    "error_log_file": "errors.log",
    "max_consecutive_errors": 5,  # Máximo de errores consecutivos
}

# Configuración de limpieza de datos
DATA_CLEANING = {
    "remove_duplicates": True,   # Eliminar datos duplicados
    "trim_whitespace": True,     # Quitar espacios al inicio y al final
    "normalize_urls": True,      # Normalizar URLs
    "validate_urls": True,       # Validar que las URLs sean correctas
}


def get_config():
    """
    Obtiene el diccionario de configuración completo

    Returns:
        dict: diccionario con toda la configuración
    """
    return {
        "download": {
            "default_num": DEFAULT_DOWNLOAD_NUM,
            "default_headless": DEFAULT_HEADLESS,
            "default_delay": DEFAULT_DELAY,
        },
        "browser": BROWSER_SETTINGS,
        "chrome_options": CHROME_OPTIONS,
        "selectors": SELECTORS,
        "files": FILE_SETTINGS,
        "retry": RETRY_SETTINGS,
        "logging": LOGGING_SETTINGS,
        "site": SITE_SETTINGS,
        "validation": VALIDATION_SETTINGS,
        "performance": PERFORMANCE_SETTINGS,
        "debug": DEBUG_SETTINGS,
        "urls": DEFAULT_URLS,
        "output": OUTPUT_FORMATS,
        "proxy": PROXY_SETTINGS,
        "error": ERROR_HANDLING,
        "cleaning": DATA_CLEANING,
    }


def update_config(**kwargs):
    """
    Actualiza la configuración

    Args:
        **kwargs: elementos de configuración a actualizar
    """
    config = get_config()

    for key, value in kwargs.items():
        if key in config:
            if isinstance(config[key], dict) and isinstance(value, dict):
                config[key].update(value)
            else:
                config[key] = value

    return config


# Configuración específica por entorno
ENVIRONMENT_CONFIGS = {
    "development": {
        "debug": {"verbose_logging": True, "save_screenshots": True},
        "browser": {"timeout": 30},
        "download": {"default_num": 10},
    },
    "production": {
        "debug": {"verbose_logging": False, "save_screenshots": False},
        "browser": {"timeout": 10},
        "download": {"default_headless": True},
    },
    "testing": {
        "debug": {"verbose_logging": True},
        "download": {"default_num": 5},
        "browser": {"timeout": 5},
    }
}


def get_environment_config(env="development"):
    """
    Obtiene la configuración de un entorno específico

    Args:
        env: nombre del entorno (development, production, testing)

    Returns:
        dict: configuración específica del entorno
    """
    base_config = get_config()
    env_config = ENVIRONMENT_CONFIGS.get(env, {})

    # Combinar configuraciones
    for section, settings in env_config.items():
        if section in base_config:
            base_config[section].update(settings)

    return base_config
