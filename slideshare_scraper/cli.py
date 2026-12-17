#!/usr/bin/env python3
"""
Interfaz de línea de comandos del extractor de SlideShare

Contiene el análisis de argumentos y la lógica principal de ejecución.
"""

import os
import time
import argparse

from .constants import SUPPORTED_CATEGORIES, SUPPORTED_SECTIONS
from .utils import (
    validate_category, validate_section, generate_output_path,
    save_scrape_info, move_files_to_output_path, count_csv_data,
    find_latest_files_by_pattern, get_category_url
)
from .scraper import SlideShareScraper
from .parallel import execute_parallel_tasks, warmup_webdriver, retry_failed_tasks


def parse_arguments():
    """Analiza los argumentos de línea de comandos"""
    parser = argparse.ArgumentParser(
        description="Extractor de SlideShare - obtiene datos de presentaciones de distintas secciones",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Categorías soportadas:
{', '.join(SUPPORTED_CATEGORIES)}

Tipos de sección soportados:
  featured  - sección "Featured in XXX" (predeterminada)
  popular   - sección "Most popular in XXX"
  new       - sección "New in XXX"
  all       - todos los tipos de sección

Ejemplos de uso:
  python 1_get_urls.py                                   # Configuración predeterminada (business, featured, 100 elementos)
  python 1_get_urls.py -c technology -s popular -n 50    # 50 elementos de la sección popular de technology
  python 1_get_urls.py -c all -s all -n 20               # 20 elementos de cada sección de todas las categorías, en paralelo
  python 1_get_urls.py -c all -s featured -p 5           # Sección featured de todas las categorías con 5 ventanas en paralelo
  python 1_get_urls.py -s new --headless                 # Sección new, en modo sin interfaz
        """
    )

    parser.add_argument(
        "-c", "--category",
        default="business",
        help="Categoría a extraer (predeterminada: business); use 'all' para todas las categorías"
    )

    parser.add_argument(
        "-s", "--section",
        default="featured",
        help="Tipo de sección a extraer (predeterminada: featured); opciones: featured, popular, new, all"
    )

    parser.add_argument(
        "-n", "--num",
        type=int,
        default=100,
        help="Cantidad de elementos a extraer (predeterminada: 100)"
    )

    parser.add_argument(
        "-o", "--output-dir",
        default="output_url",
        help="Directorio de salida (predeterminado: output_url)"
    )

    parser.add_argument(
        "--headless",
        action="store_true",
        help="Ejecutar en modo sin interfaz (no muestra la ventana del navegador)"
    )

    parser.add_argument(
        "-p", "--parallel",
        type=int,
        default=10,
        help="Número de ventanas en paralelo al usar la opción 'all' (predeterminado: 10)"
    )

    parser.add_argument(
        "--list-categories",
        action="store_true",
        help="Listar todas las categorías soportadas"
    )

    parser.add_argument(
        "--list-sections",
        action="store_true",
        help="Listar todos los tipos de sección soportados"
    )

    return parser.parse_args()


def handle_list_commands(args):
    """Procesa los comandos de listado"""
    if args.list_categories:
        print("Categorías soportadas:")
        for category in SUPPORTED_CATEGORIES:
            print(f"  - {category}")
        return True

    if args.list_sections:
        print("Tipos de sección soportados:")
        for section in SUPPORTED_SECTIONS:
            print(f"  - {section}")
        return True

    return False


def validate_arguments(args):
    """Valida los argumentos de línea de comandos"""
    # Validar la categoría
    if not validate_category(args.category, SUPPORTED_CATEGORIES):
        print(f"Error: categoría no soportada '{args.category}'")
        print(f"Categorías soportadas: {', '.join(SUPPORTED_CATEGORIES)}")
        print("O use 'all' para extraer todas las categorías")
        return False

    # Validar el tipo de sección
    if not validate_section(args.section, SUPPORTED_SECTIONS):
        print(f"Error: tipo de sección no soportado '{args.section}'")
        print(f"Tipos de sección soportados: {', '.join(SUPPORTED_SECTIONS)}")
        print("O use 'all' para extraer todos los tipos de sección")
        return False

    return True


def execute_parallel_mode(args, categories, sections, total_tasks):
    """Ejecuta el modo en paralelo"""
    print(f"🚀 Modo de extracción en paralelo: {len(categories)} categorías × {len(sections)} tipos de sección = {total_tasks} tareas")
    print(f"📊 Cada tarea extrae {args.num} elementos")
    print(f"🔧 Usando {args.parallel} ventanas en paralelo")
    print(f"💡 Modo: {'sin interfaz' if args.headless else 'navegador visible'}")

    # Generar la ruta de salida
    output_path = generate_output_path(
        category=args.category,
        section=args.section,
        num=args.num,
        window_num=args.parallel,
        headless=args.headless
    )
    print(f"📁 Ruta de salida: {output_path}")

    # Precalentar WebDriver para evitar conflictos de descarga en paralelo
    if not warmup_webdriver():
        print("⚠️  Falló el precalentamiento de WebDriver, pero se continuará...")

    # Preparar la lista de tareas
    tasks = []
    task_id = 0
    for category in categories:
        for section in sections:
            task_id += 1
            tasks.append({
                "task_id": task_id,
                "category": category,
                "section": section,
                "download_num": args.num,
                "headless": args.headless,
                "output_path": output_path
            })

    # Ejecutar las tareas en paralelo
    start_time = time.time()
    results = execute_parallel_tasks(tasks, args.parallel)
    end_time = time.time()

    return process_parallel_results(results, output_path, args, start_time, end_time, total_tasks)


def process_parallel_results(results, output_path, args, start_time, end_time, total_tasks):
    """Procesa los resultados en paralelo"""
    # Mostrar el resumen de resultados
    print("\n" + "="*70)
    print("📋 Resumen de ejecución de tareas")
    print("="*70)

    successful_tasks = [r for r in results if r["success"]]
    failed_tasks = [r for r in results if not r["success"]]
    total_data = sum(r["data_count"] for r in successful_tasks)
    execution_time = end_time - start_time

    print(f"✅ Tareas exitosas: {len(successful_tasks)}/{total_tasks}")
    print(f"❌ Tareas fallidas: {len(failed_tasks)}/{total_tasks}")
    print(f"📊 Total extraído: {total_data} elementos")
    print(f"⏱️  Tiempo de ejecución: {execution_time:.1f} segundos")

    # Mover los archivos a la nueva ruta de salida
    if successful_tasks:
        print(f"\n📁 Moviendo archivos a: {output_path}")
        moved_files = move_files_to_output_path("output_url", output_path, ".csv")

        for result in successful_tasks:
            if result['filename'] in moved_files:
                print(f"   ✅ {result['filename']} ({result['data_count']} elementos)")

        # Guardar la información de la extracción
        parameters = {
            "category": args.category,
            "section": args.section,
            "num": args.num,
            "window_num": args.parallel,
            "headless": args.headless
        }

        results_info = {
            "total_tasks": total_tasks,
            "successful_tasks": len(successful_tasks),
            "failed_tasks": len(failed_tasks),
            "total_data": total_data,
            "execution_time": execution_time,
            "files": moved_files
        }

        save_scrape_info(output_path, parameters, results_info)

    return failed_tasks


def execute_single_mode(args, categories, sections):
    """Ejecuta el modo de tarea única"""
    print(f"📝 Modo de tarea única: extrayendo la sección {args.section} de la categoría {args.category}")
    print(f"📊 Cantidad objetivo: {args.num} elementos")

    category = categories[0]
    section = sections[0]
    url = get_category_url(category)

    # Generar la ruta de salida
    output_path = generate_output_path(
        category=args.category,
        section=args.section,
        num=args.num,
        headless=args.headless
    )
    print(f"📁 Ruta de salida: {output_path}")

    # Crear la instancia del extractor
    scraper = SlideShareScraper(
        download_num=args.num,
        headless=args.headless,
        section_type=section
    )

    # Iniciar la extracción
    start_time = time.time()
    scraper.scrape_slideshare(url)
    end_time = time.time()

    # Procesar el resultado de la tarea única
    execution_time = end_time - start_time

    # Comprobar los archivos generados
    section_name = section.capitalize()
    output_dir = "output_url"
    generated_files = find_latest_files_by_pattern(output_dir, f"_{section_name}.csv")

    if generated_files:
        # Mover los archivos a la nueva ruta de salida
        moved_files = move_files_to_output_path(output_dir, output_path, f"_{section_name}.csv")

        print(f"\n📁 Moviendo archivos a: {output_path}")
        total_data = 0

        for filename in moved_files:
            filepath = os.path.join(output_path, filename)
            data_count = count_csv_data(filepath)
            total_data += data_count
            print(f"   ✅ {filename} ({data_count} elementos)")

        # Guardar la información de la extracción
        parameters = {
            "category": args.category,
            "section": args.section,
            "num": args.num,
            "headless": args.headless
        }

        results_info = {
            "total_tasks": 1,
            "successful_tasks": 1,
            "failed_tasks": 0,
            "total_data": total_data,
            "execution_time": execution_time,
            "files": moved_files
        }

        save_scrape_info(output_path, parameters, results_info)
    else:
        print("⚠️  No se encontraron archivos generados")


def main():
    """Función principal"""
    args = parse_arguments()

    # Procesar comandos de listado
    if handle_list_commands(args):
        return

    # Validar argumentos
    if not validate_arguments(args):
        return

    # Determinar las categorías y tipos de sección a extraer
    categories = SUPPORTED_CATEGORIES if args.category == "all" else [args.category]
    sections = SUPPORTED_SECTIONS if args.section == "all" else [args.section]

    total_tasks = len(categories) * len(sections)

    # Comprobar si se necesita procesamiento en paralelo
    use_parallel = (args.category == "all" or args.section == "all") and total_tasks > 1

    if use_parallel:
        # Modo en paralelo
        failed_tasks = execute_parallel_mode(args, categories, sections, total_tasks)

        # Procesar las tareas fallidas
        if failed_tasks:
            print(f"\n⚠️  Tareas fallidas:")
            for result in failed_tasks:
                print(f"   - {result['category']}_{result['section']}: {result['error']}")

            # Preguntar si se quieren reintentar las tareas fallidas
            if len(failed_tasks) > 0:
                print(f"\n🔄 Se encontraron {len(failed_tasks)} tareas fallidas. ¿Desea hacer un reintento adicional?")
                print("Sugerencia: reintente las tareas fallidas con menos ventanas en paralelo")
                retry_choice = input("¿Reintentar las tareas fallidas? (y/n): ").lower().strip()

                if retry_choice == 'y':
                    retry_failed_tasks(failed_tasks, args)

    else:
        # Modo de tarea única
        execute_single_mode(args, categories, sections)

    print(f"\n{'='*70}")
    print("🎉 ¡Todas las tareas completadas!")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
