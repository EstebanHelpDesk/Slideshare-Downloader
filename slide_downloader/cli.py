#!/usr/bin/env python3
"""
Herramienta de descarga de presentaciones de SlideShare - Interfaz de línea de comandos

Descarga todas las imágenes de diapositivas de cada presentación según los enlaces del archivo CSV.
"""

import argparse
import sys

from slideshare_scraper.downloader import SlideShareDownloader
from .validator import ArgumentValidator
from .processor import ResultProcessor


def parse_arguments():
    """Analiza los argumentos de línea de comandos"""
    parser = argparse.ArgumentParser(
        description="Herramienta de descarga de imágenes de presentaciones de SlideShare",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  # Descargar desde un directorio con marca de tiempo (forma recomendada)
  python 2_download_slide.py --folder "2025-06-23_02-34-27_category=business_section=featured_num=3_headless"

  # Descargar desde un único archivo CSV
  python 2_download_slide.py --csv-file output_url/2025-06-23_01-13-35_category=all_section=all_num=100_window=30/Business_Featured.csv

  # Descargar desde el directorio más reciente de output_url
  python 2_download_slide.py --from-latest

  # Descargar una categoría específica
  python 2_download_slide.py --from-latest -c business

  # Descargar un tipo de sección específico
  python 2_download_slide.py --from-latest -s featured

  # Usar modo sin interfaz (headless)
  python 2_download_slide.py --folder "folder_name" --headless

  # Descarga en paralelo con varios hilos (3 hilos de trabajo)
  python 2_download_slide.py --folder "folder_name" -p 3
        """
    )

    # Opciones de fuente de entrada (mutuamente excluyentes)
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument(
        "--csv-file",
        help="Ruta de un único archivo CSV"
    )
    source_group.add_argument(
        "--folder",
        help="Nombre del directorio con marca de tiempo (ej.: 2025-06-23_02-34-27_category=business_section=featured_num=3_headless)"
    )
    source_group.add_argument(
        "--from-latest",
        action="store_true",
        help="Descargar desde el directorio más reciente de output_url"
    )

    # Opciones de filtrado
    parser.add_argument(
        "-c", "--category",
        help="Filtro de categoría (se usa junto con --from-latest o --folder)"
    )
    parser.add_argument(
        "-s", "--section",
        help="Filtro de sección (se usa junto con --from-latest o --folder)"
    )

    # Opciones de salida
    parser.add_argument(
        "-o", "--output-dir",
        help="Directorio de salida (predeterminado: output_files)"
    )

    # Opciones de descarga
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Ejecutar en modo sin interfaz (no muestra la ventana del navegador)"
    )
    parser.add_argument(
        "-d", "--delay",
        type=float,
        default=1.0,
        help="Intervalo entre descargas (segundos, predeterminado: 1.0)"
    )
    parser.add_argument(
        "-r", "--max-retries",
        type=int,
        default=3,
        help="Número máximo de reintentos (predeterminado: 3)"
    )
    parser.add_argument(
        "-p", "--parallel",
        type=int,
        default=1,
        help="Número de hilos de trabajo en paralelo (predeterminado: 1)"
    )

    return parser.parse_args()


def main():
    """Función principal"""
    args = parse_arguments()

    # Validar argumentos
    validator = ArgumentValidator()
    if not validator.validate(args):
        sys.exit(1)

    # Crear el descargador
    downloader = SlideShareDownloader(
        headless=args.headless,
        download_delay=args.delay,
        max_retries=args.max_retries,
        parallel_workers=args.parallel
    )

    print("🚀 Iniciando la descarga de presentaciones de SlideShare...")
    print(f"💡 Modo: {'sin interfaz (headless)' if args.headless else 'navegador visible'}")
    print(f"⏱️  Intervalo de descarga: {args.delay} segundos")
    print(f"🔄 Reintentos máximos: {args.max_retries}")
    print(f"🔀 Hilos en paralelo: {args.parallel}")

    try:
        # Ejecutar la descarga
        from .downloader import SlideDownloader
        slide_downloader = SlideDownloader(downloader)
        results = slide_downloader.execute_download(args)

        # Procesar los resultados
        processor = ResultProcessor(downloader)
        processor.process_results(results)

    except KeyboardInterrupt:
        print("\n⏹️  Descarga interrumpida por el usuario")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Ocurrió un error durante la descarga: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
