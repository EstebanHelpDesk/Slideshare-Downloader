#!/usr/bin/env python3
"""
Definición de constantes del extractor de SlideShare

Contiene todas las categorías y tipos de sección soportados, y otras constantes.
"""

# Lista de categorías soportadas
SUPPORTED_CATEGORIES = [
    "business",
    "mobile",
    "social-media",
    "marketing",
    "technology",
    "art-photos",
    "career",
    "design",
    "education",
    "presentations-public-speaking",
    "government-nonprofit",
    "healthcare",
    "internet",
    "law",
    "leadership-management",
    "automotive",
    "engineering",
    "software",
    "recruiting-hr",
    "retail",
    "sales",
    "services",
    "science",
    "small-business-entrepreneurship",
    "food",
    "environment",
    "economy-finance",
    "data-analytics",
    "investor-relations",
    "sports",
    "spiritual",
    "news-politics",
    "travel",
    "self-improvement",
    "real-estate",
    "entertainment-humor",
    "health-medicine",
    "devices-hardware",
    "lifestyle"
]

# Tipos de sección soportados
SUPPORTED_SECTIONS = [
    "featured",
    "popular",
    "new"
]

# Texto que identifica cada tipo de sección en la página
SECTION_PATTERNS = {
    "featured": "Featured in",
    "popular": "Most popular in",
    "new": "New in"
}

# Configuración predeterminada
DEFAULT_SETTINGS = {
    "download_num": 100,
    "window_num": 10,
    "headless": False,
    "max_retries": 2,
    "startup_delay_range": (0, 3),
    "retry_delay_range": (5, 15)
}

# URL base de SlideShare
SLIDESHARE_BASE_URL = "https://www.slideshare.net"
SLIDESHARE_CATEGORY_URL_TEMPLATE = f"{SLIDESHARE_BASE_URL}/category/{{category}}"

# Constantes de salida
OUTPUT_BASE_DIR = "output_url"
SCRAPE_INFO_FILENAME = "scrape_info.json"

# Formato de la ruta de archivos
PATH_FORMAT_TEMPLATE = "{date}_{time}_category={category}_section={section}_num={num}"
PATH_OPTIONAL_COMPONENTS = {
    "window": "window={window_num}",
    "headless": "headless"
}

# Formatos de fecha y hora
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H-%M-%S"
TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%S"

# Constantes del CSV
CSV_FIELDS = ["Número", "Título", "Enlace"]
CSV_ENCODING = "utf-8-sig"
CSV_DELIMITER = ","

# Constantes del log
LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"
LOG_LEVEL = "INFO"
LOG_FILENAME = "slideshare_scraper.log"

# Constantes del navegador
BROWSER_TYPES = ["chrome", "edge"]
DEFAULT_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
DEFAULT_WINDOW_SIZE = "1920,1080"

# Constantes de manejo de errores
MAX_CONSECUTIVE_ERRORS = 3
CONNECTION_TIMEOUT = 30
PAGE_LOAD_TIMEOUT = 60

# Constantes de validación
MIN_TITLE_LENGTH = 5
MAX_TITLE_LENGTH = 500
REQUIRED_URL_PARTS = ["slideshare.net"]
