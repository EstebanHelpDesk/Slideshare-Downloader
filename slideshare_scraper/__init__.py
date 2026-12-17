#!/usr/bin/env python3
"""
Módulo extractor de SlideShare

Este módulo ofrece todas las funciones para extraer datos de SlideShare, incluyendo:
- Modos de extracción individual y en paralelo
- Soporte para varias categorías y tipos de sección
- Reintentos inteligentes
- Gestión detallada de las rutas de salida

Componentes principales:
- scraper: clase principal del extractor
- parallel: procesamiento en paralelo
- utils: funciones auxiliares
- constants: definición de constantes
- cli: interfaz de línea de comandos
"""

from .scraper import SlideShareScraper
from .downloader import SlideShareDownloader
from .constants import SUPPORTED_CATEGORIES, SUPPORTED_SECTIONS
from .utils import get_category_url, generate_output_path, save_scrape_info
from .parallel import execute_parallel_tasks, execute_single_task, warmup_webdriver, retry_failed_tasks
from .cli import parse_arguments, main

__version__ = "2.0.0"
__author__ = "SlideShare Scraper Team"
__email__ = "support@slideshare-scraper.com"

__all__ = [
    # Clases principales
    "SlideShareScraper",
    "SlideShareDownloader",

    # Constantes
    "SUPPORTED_CATEGORIES",
    "SUPPORTED_SECTIONS",

    # Funciones auxiliares
    "get_category_url",
    "generate_output_path",
    "save_scrape_info",

    # Procesamiento en paralelo
    "execute_parallel_tasks",
    "execute_single_task",
    "warmup_webdriver",
    "retry_failed_tasks",

    # Interfaz de línea de comandos
    "parse_arguments",
    "main",
]
