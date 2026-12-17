"""
Paquete de la herramienta de descarga de presentaciones de SlideShare

Este paquete permite descargar las imágenes de presentaciones a partir de URLs de SlideShare.
"""

__version__ = "1.0.0"
__author__ = "SlideShare Downloader Team"

from .cli import main
from .downloader import SlideDownloader
from .validator import ArgumentValidator
from .processor import ResultProcessor

__all__ = [
    "main",
    "SlideDownloader",
    "ArgumentValidator",
    "ResultProcessor"
]
