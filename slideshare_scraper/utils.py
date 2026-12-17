#!/usr/bin/env python3
"""
Funciones auxiliares del extractor de SlideShare

Contiene funciones para manejo de rutas, operaciones con archivos, generación de URLs, etc.
"""

import os
import sys
import json
from datetime import datetime
from typing import Dict, List, Optional

from .constants import (
    SLIDESHARE_CATEGORY_URL_TEMPLATE,
    OUTPUT_BASE_DIR,
    SCRAPE_INFO_FILENAME,
    PATH_FORMAT_TEMPLATE,
    PATH_OPTIONAL_COMPONENTS,
    DATE_FORMAT,
    TIME_FORMAT,
    TIMESTAMP_FORMAT
)


def get_category_url(category: str) -> str:
    """
    Genera la URL de SlideShare a partir del nombre de la categoría

    Args:
        category: nombre de la categoría

    Returns:
        URL completa de la categoría en SlideShare
    """
    return SLIDESHARE_CATEGORY_URL_TEMPLATE.format(category=category)


def generate_output_path(category: str, section: str, num: int,
                        window_num: Optional[int] = None,
                        headless: bool = False) -> str:
    """
    Genera la ruta de salida detallada

    Formato: output/{YYYY-MM-DD}_{HH-MM-SS}_category={category}_section={section}_num={num}[_window={window_num}][_headless]/

    Args:
        category: nombre de la categoría
        section: tipo de sección
        num: cantidad a extraer
        window_num: número de ventanas en paralelo (opcional)
        headless: si se usa modo sin interfaz

    Returns:
        ruta de salida completa
    """
    # Generar la marca de tiempo
    now = datetime.now()
    date_str = now.strftime(DATE_FORMAT)
    time_str = now.strftime(TIME_FORMAT)

    # Componentes básicos de la ruta
    path_components = [
        PATH_FORMAT_TEMPLATE.format(
            date=date_str,
            time=time_str,
            category=category,
            section=section,
            num=num
        )
    ]

    # Añadir componentes opcionales
    if window_num is not None and window_num > 1:
        path_components.append(PATH_OPTIONAL_COMPONENTS["window"].format(window_num=window_num))

    if headless:
        path_components.append(PATH_OPTIONAL_COMPONENTS["headless"])

    # Componer la ruta
    folder_name = "_".join(path_components)
    return os.path.join(OUTPUT_BASE_DIR, folder_name)


def save_scrape_info(output_dir: str, parameters: Dict, results: Dict) -> None:
    """
    Guarda la información de la extracción en un archivo JSON

    Args:
        output_dir: directorio de salida
        parameters: parámetros de la extracción
        results: resultados de la extracción
    """
    try:
        # Asegurar que el directorio existe
        ensure_directory_exists(output_dir)

        # Preparar la información
        scrape_info = {
            "timestamp": datetime.now().strftime(TIMESTAMP_FORMAT),
            "parameters": parameters,
            "results": results,
            "system_info": get_system_info()
        }

        # Guardar en el archivo
        info_file = os.path.join(output_dir, SCRAPE_INFO_FILENAME)
        with open(info_file, 'w', encoding='utf-8') as f:
            json.dump(scrape_info, f, indent=2, ensure_ascii=False)

        print(f"📄 Información de la extracción guardada en: {info_file}")

    except Exception as e:
        print(f"⚠️  Error al guardar la información de la extracción: {e}")


def get_system_info() -> Dict[str, str]:
    """
    Obtiene información del sistema

    Returns:
        diccionario con la información del sistema
    """
    return {
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "platform": os.name,
        "browser": "Edge/Chrome"
    }


def ensure_directory_exists(directory: str) -> None:
    """
    Asegura que el directorio exista; si no existe, lo crea

    Args:
        directory: ruta del directorio
    """
    if not os.path.exists(directory):
        os.makedirs(directory)


def move_files_to_output_path(source_dir: str, target_dir: str,
                             file_pattern: str = None) -> List[str]:
    """
    Mueve archivos del directorio de origen al directorio de destino

    Args:
        source_dir: directorio de origen
        target_dir: directorio de destino
        file_pattern: patrón de archivo (opcional)

    Returns:
        lista de archivos movidos correctamente
    """
    moved_files = []

    if not os.path.exists(source_dir):
        return moved_files

    # Asegurar que el directorio de destino existe
    ensure_directory_exists(target_dir)

    # Mover archivos
    for filename in os.listdir(source_dir):
        if file_pattern and not filename.endswith(file_pattern):
            continue

        source_path = os.path.join(source_dir, filename)
        target_path = os.path.join(target_dir, filename)

        try:
            os.rename(source_path, target_path)
            moved_files.append(filename)
        except Exception as e:
            print(f"⚠️  Error al mover el archivo {filename}: {e}")

    return moved_files


def count_csv_data(filepath: str) -> int:
    """
    Cuenta las filas de datos de un CSV (sin contar la cabecera)

    Args:
        filepath: ruta del archivo CSV

    Returns:
        número de filas de datos
    """
    try:
        with open(filepath, 'r', encoding='utf-8-sig') as f:
            return sum(1 for _ in f) - 1  # Descontar la fila de cabecera
    except Exception:
        return 0


def find_latest_files_by_pattern(directory: str, pattern: str) -> List[str]:
    """
    Busca los archivos más recientes que coincidan con un patrón

    Args:
        directory: directorio de búsqueda
        pattern: patrón de archivo

    Returns:
        lista de archivos que coinciden (ordenados por fecha de modificación)
    """
    if not os.path.exists(directory):
        return []

    matching_files = []
    for filename in os.listdir(directory):
        if filename.endswith(pattern):
            filepath = os.path.join(directory, filename)
            mtime = os.path.getmtime(filepath)
            matching_files.append((filename, mtime))

    # Ordenar por fecha de modificación (los más recientes primero)
    matching_files.sort(key=lambda x: x[1], reverse=True)

    return [filename for filename, _ in matching_files]


def format_execution_time(seconds: float) -> str:
    """
    Da formato al tiempo de ejecución

    Args:
        seconds: segundos

    Returns:
        texto con el tiempo formateado
    """
    if seconds < 60:
        return f"{seconds:.1f} s"
    elif seconds < 3600:
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        return f"{int(minutes)} min {remaining_seconds:.1f} s"
    else:
        hours = seconds // 3600
        remaining_minutes = (seconds % 3600) // 60
        return f"{int(hours)} h {int(remaining_minutes)} min"


def validate_category(category: str, supported_categories: List[str]) -> bool:
    """
    Verifica si la categoría está soportada

    Args:
        category: nombre de la categoría
        supported_categories: lista de categorías soportadas

    Returns:
        si está soportada
    """
    return category == "all" or category in supported_categories


def validate_section(section: str, supported_sections: List[str]) -> bool:
    """
    Verifica si el tipo de sección está soportado

    Args:
        section: tipo de sección
        supported_sections: lista de tipos de sección soportados

    Returns:
        si está soportado
    """
    return section == "all" or section in supported_sections
