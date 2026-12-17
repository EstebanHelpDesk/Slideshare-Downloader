#!/usr/bin/env python3
"""
Herramienta de extracción de URLs de SlideShare - Paso 1: recolectar URLs de presentaciones

Este es el primer paso de la herramienta de descarga de SlideShare. Se encarga de extraer
del sitio SlideShare los enlaces (URL) y títulos de las presentaciones, y los guarda en
un archivo CSV para usarlo en el paso 2.

Características:
- Soporta más de 40 categorías y 3 tipos de sección
- Modo de extracción en paralelo (hasta 10 ventanas)
- Reintentos inteligentes y manejo de errores
- Seguimiento detallado del progreso y registro (log)
- Genera automáticamente directorios con marca de tiempo y metadatos

Ejemplos de uso básico:
    # Usar la configuración predeterminada (business, featured, 100 elementos)
    python 1_get_urls.py

    # Extraer una categoría y sección específicas
    python 1_get_urls.py -c technology -s popular -n 50

    # Usar modo sin interfaz (headless; recomendado para extracciones grandes)
    python 1_get_urls.py -c business -s featured -n 100 --headless

Ejemplos de extracción en paralelo:
    # Extraer en paralelo la sección featured de todas las categorías
    python 1_get_urls.py -c all -s featured -n 50 -p 10 --headless

    # Extraer en paralelo todas las secciones de una sola categoría
    python 1_get_urls.py -c business -s all -n 30 -p 3

    # Extracción en paralelo a gran escala
    python 1_get_urls.py -c all -s all -n 20 -p 5 --headless

Ver opciones disponibles:
    # Listar todas las categorías soportadas
    python 1_get_urls.py --list-categories

    # Listar todos los tipos de sección soportados
    python 1_get_urls.py --list-sections

    # Ver la ayuda completa
    python 1_get_urls.py --help

Resultado:
    Al terminar, se crea un directorio con marca de tiempo dentro de output_url/, que contiene:
    - Archivo CSV: lista de títulos y URLs de las presentaciones
    - Archivo JSON: metadatos y estadísticas de la extracción

Siguiente paso:
    Al terminar la extracción, use 2_download_slide.py para descargar las imágenes:
    python 2_download_slide.py --from-latest

Para más detalles consulte:
- README.md - Guía de uso completa
"""

from slideshare_scraper.cli import main

if __name__ == "__main__":
    main()
