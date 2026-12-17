#!/usr/bin/env python3
"""
Ejemplos de uso de la herramienta de descarga de SlideShare

Este archivo contiene ejemplos completos de distintos escenarios, mostrando cómo usar el flujo
de trabajo de dos pasos para extraer URLs de SlideShare y descargar las imágenes de presentaciones.

Antes de ejecutarlo, asegúrese de:
1. Haber instalado todas las dependencias: pip install -r requirements.txt
2. Tener instalado el navegador Chrome o Edge
3. Tener conexión a internet
"""

import os
import subprocess
import time
from datetime import datetime


def run_command(command, description):
    """Ejecuta un comando y muestra el resultado"""
    print(f"\n{'='*60}")
    print(f"🚀 {description}")
    print(f"{'='*60}")
    print(f"Ejecutando: {command}")
    print("-" * 60)

    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ ¡Ejecución exitosa!")
            if result.stdout:
                print("Salida:")
                print(result.stdout)
        else:
            print("❌ ¡Falló la ejecución!")
            if result.stderr:
                print("Error:")
                print(result.stderr)
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Excepción durante la ejecución: {e}")
        return False


def example_basic_workflow():
    """Ejemplo 1: flujo de trabajo básico"""
    print("\n" + "="*80)
    print("📚 Ejemplo 1: flujo básico - extraer la sección featured de la categoría business")
    print("="*80)

    # Paso 1: extraer URLs
    success1 = run_command(
        "python 1_get_urls.py -c business -s featured -n 10 --headless",
        "Paso 1: extraer URLs de la sección featured de business (10 elementos)"
    )

    if success1:
        time.sleep(2)  # Esperar a que termine la escritura del archivo

        # Paso 2: descargar las presentaciones
        success2 = run_command(
            "python 2_download_slide.py --from-latest -c business -s featured",
            "Paso 2: descargar las imágenes de las presentaciones recién extraídas"
        )

        if success2:
            print("\n🎉 ¡Flujo básico completado!")
            print("📁 Revise el directorio output_files/ para ver las imágenes descargadas")
        else:
            print("\n⚠️ Falló la descarga de presentaciones; revise el archivo de log")
    else:
        print("\n⚠️ Falló la extracción de URLs; revise la conexión y la configuración del navegador")


def example_parallel_workflow():
    """Ejemplo 2: flujo de trabajo en paralelo"""
    print("\n" + "="*80)
    print("⚡ Ejemplo 2: flujo en paralelo - extracción y descarga eficientes")
    print("="*80)

    # Paso 1: extraer varias categorías en paralelo
    success1 = run_command(
        "python 1_get_urls.py -c technology,design -s popular -n 5 -p 2 --headless",
        "Paso 1: extraer en paralelo la sección popular de technology y design (5 elementos cada una)"
    )

    if success1:
        time.sleep(2)

        # Paso 2: descarga en paralelo
        success2 = run_command(
            "python 2_download_slide.py --from-latest -p 2",
            "Paso 2: descargar las imágenes con 2 hilos de trabajo en paralelo"
        )

        if success2:
            print("\n🎉 ¡Flujo en paralelo completado!")
            print("📁 Revise el directorio output_files/ para ver las imágenes descargadas")


def example_specific_category():
    """Ejemplo 3: extracción a fondo de una categoría específica"""
    print("\n" + "="*80)
    print("🎯 Ejemplo 3: extracción a fondo - todas las secciones de la categoría technology")
    print("="*80)

    # Paso 1: extraer todas las secciones de technology
    success1 = run_command(
        "python 1_get_urls.py -c technology -s all -n 8 -p 3 --headless",
        "Paso 1: extraer todas las secciones de technology (featured, popular, new; 8 elementos cada una)"
    )

    if success1:
        time.sleep(2)

        # Paso 2: descargar la categoría, con el navegador visible para supervisar
        success2 = run_command(
            "python 2_download_slide.py --from-latest -c technology -d 1.5",
            "Paso 2: descargar las presentaciones de technology con el navegador visible (modo predeterminado)"
        )

        if success2:
            print("\n🎉 ¡Extracción a fondo de la categoría completada!")


def example_csv_file_download():
    """Ejemplo 4: descarga desde un archivo CSV"""
    print("\n" + "="*80)
    print("📄 Ejemplo 4: descargar presentaciones desde un archivo CSV específico")
    print("="*80)

    # Primero comprobar si existen archivos CSV
    output_dir = "output_url"
    if os.path.exists(output_dir):
        csv_files = []
        for root, dirs, files in os.walk(output_dir):
            for file in files:
                if file.endswith('.csv'):
                    csv_files.append(os.path.join(root, file))

        if csv_files:
            # Usar el primer archivo CSV encontrado
            csv_file = csv_files[0]
            print(f"📁 Archivo CSV encontrado: {csv_file}")

            success = run_command(
                f'python 2_download_slide.py --csv-file "{csv_file}" -p 2',
                f"Descargar presentaciones desde el archivo CSV: {os.path.basename(csv_file)}"
            )

            if success:
                print("\n🎉 ¡Descarga desde el CSV completada!")
        else:
            print("⚠️ No se encontraron archivos CSV; ejecute primero el paso 1 para extraer URLs")
    else:
        print("⚠️ El directorio output_url no existe; ejecute primero el paso 1 para extraer URLs")


def example_help_and_info():
    """Ejemplo 5: ver la ayuda y las opciones disponibles"""
    print("\n" + "="*80)
    print("ℹ️ Ejemplo 5: ver la ayuda y las opciones disponibles")
    print("="*80)

    # Ver la ayuda del paso 1
    run_command(
        "python 1_get_urls.py --help",
        "Ver la ayuda completa del paso 1 (extracción de URLs)"
    )

    # Ver las categorías soportadas
    run_command(
        "python 1_get_urls.py --list-categories",
        "Listar todas las categorías soportadas"
    )

    # Ver los tipos de sección soportados
    run_command(
        "python 1_get_urls.py --list-sections",
        "Listar todos los tipos de sección soportados"
    )

    # Ver la ayuda del paso 2
    run_command(
        "python 2_download_slide.py --help",
        "Ver la ayuda completa del paso 2 (descarga de presentaciones)"
    )


def main():
    """Función principal - ejecuta todos los ejemplos"""
    print("🎯 Ejemplos de uso de la herramienta de descarga de SlideShare")
    print("=" * 80)
    print("Este script muestra ejemplos completos de distintos escenarios de uso")
    print("Asegúrese de haber instalado todas las dependencias y de tener conexión a internet")
    print("\n⚠️ Atención: estos ejemplos realizan extracciones y descargas reales")
    print("Si solo quiere ver los comandos, lea directamente el código de este archivo")

    choice = input("\n¿Desea ejecutar los ejemplos? (y/n): ").lower().strip()

    if choice != 'y':
        print("👋 Ejecución cancelada; puede consultar los comandos de ejemplo en este archivo")
        return

    print(f"\n🕐 Hora de inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        # Ejecutar los distintos ejemplos
        example_help_and_info()      # Primero ver la ayuda
        example_basic_workflow()     # Flujo básico
        example_parallel_workflow()  # Flujo en paralelo
        example_specific_category()  # Extracción de una categoría específica
        example_csv_file_download()  # Descarga desde CSV

        print(f"\n🕐 Hora de fin: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("\n🎉 ¡Todos los ejemplos se ejecutaron!")
        print("📁 Revise los siguientes directorios:")
        print("   - output_url/: listas de URLs extraídas")
        print("   - output_files/: imágenes de presentaciones descargadas")
        print("📝 Archivos de log:")
        print("   - slideshare_scraper.log: log de extracción de URLs")
        print("   - slideshare_downloader.log: log de descarga de presentaciones")

    except KeyboardInterrupt:
        print("\n⏹️ Ejecución interrumpida por el usuario")
    except Exception as e:
        print(f"\n❌ Ocurrió un error durante la ejecución: {e}")


if __name__ == "__main__":
    main()
