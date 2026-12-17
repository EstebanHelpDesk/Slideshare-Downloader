#!/usr/bin/env python3
"""
Herramienta de descarga de presentaciones de SlideShare - Paso 2: descargar las imágenes

Este es el segundo paso de la herramienta de descarga de SlideShare. Lee el archivo CSV
generado en el paso 1 y descarga todas las imágenes de diapositivas de cada presentación.

Características:
- Conversión automática de formato de imagen (WebP → JPEG)
- Nombres de archivo inteligentes y organización en carpetas
- Modo de descarga en paralelo (multihilo)
- Reanudación de descargas y reintentos ante errores
- Selección flexible de la fuente de entrada

Requisito previo:
Primero debe ejecutar 1_get_urls.py para obtener la lista de URLs de SlideShare

Ejemplos de uso básico:
    # Descargar a partir del resultado de extracción más reciente
    python 2_download_slide.py --from-latest

    # Descargar desde un directorio con marca de tiempo específico
    python 2_download_slide.py --folder "2025-06-23_12-30-45_category=business_section=featured_num=50_headless"

    # Descargar desde un único archivo CSV
    python 2_download_slide.py --csv-file "output_url/folder_name/Business_Featured.csv"

Ejemplos avanzados:
    # Descarga en paralelo (3 hilos de trabajo)
    python 2_download_slide.py --from-latest -p 3

    # Modo con navegador visible (para supervisar y depurar)
    python 2_download_slide.py --from-latest

    # Personalizar la espera entre descargas y el número de reintentos
    python 2_download_slide.py --from-latest -d 2.0 -r 5

    # Filtrar por categoría y sección específicas
    python 2_download_slide.py --from-latest -c business -s featured

Ejemplo de flujo de trabajo completo:
    # Paso 1: extraer URLs
    python 1_get_urls.py -c technology -s popular -n 30 --headless

    # Paso 2: descargar las imágenes de las presentaciones
    python 2_download_slide.py --from-latest -p 2

Para más detalles consulte:
- README.md - Guía de uso completa
"""

from slide_downloader import main

if __name__ == "__main__":
    main()
