#!/usr/bin/env python3
"""
Módulo de procesamiento en paralelo de SlideShare

Contiene la extracción en paralelo, la ejecución de tareas, el mecanismo de reintentos, etc.
"""

import os
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict

from .scraper import SlideShareScraper
from .utils import get_category_url, count_csv_data, find_latest_files_by_pattern
from .constants import DEFAULT_SETTINGS


def warmup_webdriver():
    """
    Precalienta el WebDriver, asegurando que el driver ya esté descargado

    Returns:
        si el precalentamiento fue exitoso
    """
    try:
        print("🔧 Precalentando WebDriver...")
        scraper = SlideShareScraper(download_num=1, headless=True, section_type="featured")
        scraper.setup_driver()
        if scraper.driver:
            scraper.driver.quit()
        print("✅ Precalentamiento de WebDriver completado")
        return True
    except Exception as e:
        print(f"⚠️  Falló el precalentamiento de WebDriver: {e}")
        return False


def execute_single_task(task_info: Dict) -> Dict:
    """
    Ejecuta una tarea de extracción individual (con reintentos)

    Args:
        task_info: diccionario con la información de la tarea

    Returns:
        resultado de la ejecución de la tarea
    """
    category = task_info["category"]
    section = task_info["section"]
    download_num = task_info["download_num"]
    headless = task_info["headless"]
    task_id = task_info["task_id"]
    max_retries = task_info.get("max_retries", DEFAULT_SETTINGS["max_retries"])

    result = {
        "task_id": task_id,
        "category": category,
        "section": section,
        "success": False,
        "error": None,
        "data_count": 0,
        "filename": None,
        "retry_count": 0
    }

    for attempt in range(max_retries + 1):
        try:
            if attempt > 0:
                # Esperar un tiempo aleatorio antes de reintentar, para no reintentar todos a la vez
                wait_time = random.uniform(*DEFAULT_SETTINGS["retry_delay_range"])
                print(f"[Tarea {task_id}] Intento {attempt + 1}, esperando {wait_time:.1f} segundos...")
                time.sleep(wait_time)

            print(f"[Tarea {task_id}] Iniciando extracción de la sección {section} de la categoría {category}")

            url = get_category_url(category)

            # Retraso de arranque, para no abrir demasiados navegadores a la vez
            startup_delay = random.uniform(*DEFAULT_SETTINGS["startup_delay_range"])
            time.sleep(startup_delay)

            scraper = SlideShareScraper(
                download_num=download_num,
                headless=headless,
                section_type=section
            )

            # Ejecutar la extracción
            scraper.scrape_slideshare(url)

            # Comprobar si el archivo se generó correctamente
            section_name = section.capitalize()
            output_dir = "output_url"

            # Buscar todos los nombres de archivo posibles
            possible_files = find_latest_files_by_pattern(output_dir, f"_{section_name}.csv")

            # Tomar el archivo más reciente (se asume que es el recién generado)
            if possible_files:
                latest_file = possible_files[0]  # Ya está ordenado por fecha
                filepath = os.path.join(output_dir, latest_file)

                # Contar las filas de datos
                data_count = count_csv_data(filepath)

                result.update({
                    "success": True,
                    "data_count": data_count,
                    "filename": latest_file,
                    "retry_count": attempt
                })
                print(f"[Tarea {task_id}] ✅ ¡Completada! {data_count} elementos extraídos → {latest_file}")
                return result

            raise FileNotFoundError("No se generó el archivo")

        except Exception as e:
            result["error"] = str(e)
            result["retry_count"] = attempt

            if attempt < max_retries:
                print(f"[Tarea {task_id}] ⚠️  Falló el intento {attempt + 1}: {e}, preparando reintento...")
            else:
                print(f"[Tarea {task_id}] ❌ Fallo definitivo: {e}")

    return result


def execute_parallel_tasks(tasks: List[Dict], window_num: int) -> List[Dict]:
    """
    Ejecuta varias tareas de extracción en paralelo (versión optimizada)

    Args:
        tasks: lista de tareas
        window_num: número de ventanas en paralelo

    Returns:
        lista de resultados de las tareas
    """
    print(f"Iniciando ejecución en paralelo de {len(tasks)} tareas con {window_num} ventanas")
    print("=" * 70)

    # Añadir la configuración de reintentos a cada tarea
    for task in tasks:
        task["max_retries"] = DEFAULT_SETTINGS["max_retries"]

    results = []
    start_time = time.time()

    with ThreadPoolExecutor(max_workers=window_num) as executor:
        # Enviar todas las tareas
        future_to_task = {
            executor.submit(execute_single_task, task): task
            for task in tasks
        }

        # Recoger los resultados
        for future in as_completed(future_to_task):
            try:
                result = future.result()
                results.append(result)

                # Mostrar el progreso
                completed = len(results)
                total = len(tasks)
                success_count = sum(1 for r in results if r["success"])
                elapsed_time = time.time() - start_time

                print(f"Progreso: {completed}/{total} tareas completadas | Exitosas: {success_count} | Tiempo: {elapsed_time:.1f}s")

            except Exception as e:
                # Manejar excepciones del hilo
                task = future_to_task[future]
                error_result = {
                    "task_id": task["task_id"],
                    "category": task["category"],
                    "section": task["section"],
                    "success": False,
                    "error": f"Excepción en el hilo: {e}",
                    "data_count": 0,
                    "filename": None,
                    "retry_count": 0
                }
                results.append(error_result)
                print(f"[Tarea {task['task_id']}] ❌ Excepción en el hilo: {e}")

    return results


def retry_failed_tasks(failed_tasks: List[Dict], args) -> None:
    """
    Reintenta las tareas fallidas

    Args:
        failed_tasks: lista de tareas fallidas
        args: argumentos de línea de comandos
    """
    print(f"\n🔄 Iniciando reintento de {len(failed_tasks)} tareas fallidas...")
    print("Usando una configuración más conservadora: 2 ventanas en paralelo y más tiempo de espera")

    # Preparar la lista de tareas a reintentar
    retry_tasks = []
    for i, failed_task in enumerate(failed_tasks, 1):
        retry_tasks.append({
            "task_id": f"reintento-{i}",
            "category": failed_task["category"],
            "section": failed_task["section"],
            "download_num": args.num,
            "headless": args.headless,
            "max_retries": 3  # Más reintentos
        })

    # Reintentar con menos ventanas en paralelo
    retry_window_num = min(2, len(retry_tasks))
    retry_results = execute_parallel_tasks(retry_tasks, retry_window_num)

    # Mostrar los resultados del reintento
    retry_successful = [r for r in retry_results if r["success"]]
    retry_failed = [r for r in retry_results if not r["success"]]

    print("\n🔄 Resumen del reintento:")
    print(f"✅ Reintentos exitosos: {len(retry_successful)}/{len(failed_tasks)}")
    print(f"❌ Siguen fallando: {len(retry_failed)}/{len(failed_tasks)}")

    if retry_successful:
        print("\n📁 Archivos obtenidos en el reintento:")
        for result in retry_successful:
            print(f"   - {result['filename']} ({result['data_count']} elementos)")

    if retry_failed:
        print("\n⚠️  Tareas que siguen fallando:")
        for result in retry_failed:
            print(f"   - {result['category']}_{result['section']}: {result['error']}")
