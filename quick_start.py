#!/usr/bin/env python3
"""
Script de inicio rápido de la herramienta de descarga de SlideShare

Este script ofrece una interfaz interactiva sencilla para que los usuarios nuevos empiecen a usar la herramienta.
"""

import os
import subprocess
import sys
from datetime import datetime


def print_header():
    """Muestra el encabezado"""
    print("=" * 70)
    print("🚀 Herramienta de descarga de SlideShare - Inicio rápido")
    print("=" * 70)
    print("Esta herramienta le ayuda a descargar las imágenes de presentaciones de SlideShare")
    print("Flujo de trabajo: 1️⃣ extraer URLs → 2️⃣ descargar imágenes")
    print("=" * 70)


def check_requirements():
    """Comprueba los requisitos básicos"""
    print("\n🔍 Comprobando requisitos del sistema...")

    # Comprobar la versión de Python
    if sys.version_info < (3, 8):
        print("❌ Versión de Python demasiado antigua; se necesita Python 3.8+")
        return False
    else:
        print(f"✅ Versión de Python: {sys.version.split()[0]}")

    # Comprobar el archivo de dependencias
    if not os.path.exists("requirements.txt"):
        print("❌ No se encontró el archivo requirements.txt")
        return False
    else:
        print("✅ Archivo requirements.txt encontrado")

    # Comprobar los archivos principales
    if not os.path.exists("1_get_urls.py"):
        print("❌ No se encontró el archivo 1_get_urls.py")
        return False
    else:
        print("✅ Archivo 1_get_urls.py encontrado")

    if not os.path.exists("2_download_slide.py"):
        print("❌ No se encontró el archivo 2_download_slide.py")
        return False
    else:
        print("✅ Archivo 2_download_slide.py encontrado")

    return True


def install_dependencies():
    """Instala las dependencias"""
    print("\n📦 Instalando paquetes de dependencias...")
    try:
        result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Dependencias instaladas correctamente")
            return True
        else:
            print(f"❌ Falló la instalación de dependencias: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Ocurrió un error durante la instalación: {e}")
        return False


def get_user_preferences():
    """Obtiene las preferencias del usuario"""
    print("\n⚙️ Configurar parámetros de extracción")
    print("-" * 30)

    # Elegir categoría
    print("📂 Elija la categoría a extraer:")
    print("1. business (negocios)")
    print("2. technology (tecnología)")
    print("3. design (diseño)")
    print("4. education (educación)")
    print("5. marketing (marketing)")

    while True:
        choice = input("Elija (1-5, predeterminado 1): ").strip()
        if choice == "" or choice == "1":
            category = "business"
            break
        elif choice == "2":
            category = "technology"
            break
        elif choice == "3":
            category = "design"
            break
        elif choice == "4":
            category = "education"
            break
        elif choice == "5":
            category = "marketing"
            break
        else:
            print("❌ Opción no válida, inténtelo de nuevo")

    # Elegir tipo de sección
    print(f"\n📋 Elija el tipo de sección de la categoría {category}:")
    print("1. featured (destacados)")
    print("2. popular (populares)")
    print("3. new (nuevos)")

    while True:
        choice = input("Elija (1-3, predeterminado 1): ").strip()
        if choice == "" or choice == "1":
            section = "featured"
            break
        elif choice == "2":
            section = "popular"
            break
        elif choice == "3":
            section = "new"
            break
        else:
            print("❌ Opción no válida, inténtelo de nuevo")

    # Elegir cantidad
    while True:
        num_input = input("\n📊 ¿Cuántos elementos desea extraer? (predeterminado 10): ").strip()
        if num_input == "":
            num = 10
            break
        try:
            num = int(num_input)
            if 1 <= num <= 100:
                break
            else:
                print("❌ La cantidad debe estar entre 1 y 100")
        except ValueError:
            print("❌ Introduzca un número válido")

    # Elegir si se muestra el navegador
    show_browser = input("\n🖥️ ¿Mostrar la ventana del navegador? (y/n, predeterminado n): ").strip().lower()
    headless = show_browser != "y"

    return {
        "category": category,
        "section": section,
        "num": num,
        "headless": headless
    }


def run_step1(params):
    """Ejecuta el paso 1: extraer URLs"""
    print("\n" + "="*50)
    print("🔍 Paso 1: extraer URLs de SlideShare")
    print("="*50)

    headless_flag = "--headless" if params["headless"] else ""
    command = f'python 1_get_urls.py -c {params["category"]} -s {params["section"]} -n {params["num"]} {headless_flag}'

    print(f"Ejecutando: {command}")
    print("-" * 50)

    try:
        result = subprocess.run(command, shell=True)
        if result.returncode == 0:
            print("✅ Paso 1 completado: URLs extraídas correctamente")
            return True
        else:
            print("❌ Falló el paso 1: no se pudieron extraer las URLs")
            return False
    except Exception as e:
        print(f"❌ Excepción al ejecutar el paso 1: {e}")
        return False


def run_step2(params):
    """Ejecuta el paso 2: descargar presentaciones"""
    print("\n" + "="*50)
    print("📥 Paso 2: descargar imágenes de las presentaciones")
    print("="*50)

    headless_flag = "--headless" if params["headless"] else ""
    command = f'python 2_download_slide.py --from-latest -c {params["category"]} -s {params["section"]} {headless_flag}'

    print(f"Ejecutando: {command}")
    print("-" * 50)

    try:
        result = subprocess.run(command, shell=True)
        if result.returncode == 0:
            print("✅ Paso 2 completado: presentaciones descargadas correctamente")
            return True
        else:
            print("❌ Falló el paso 2: no se pudieron descargar las presentaciones")
            return False
    except Exception as e:
        print(f"❌ Excepción al ejecutar el paso 2: {e}")
        return False


def show_results():
    """Muestra los resultados"""
    print("\n" + "="*50)
    print("📁 Ver resultados")
    print("="*50)

    # Revisar el directorio output_url
    if os.path.exists("output_url"):
        print("✅ Resultados de la extracción de URLs:")
        for item in os.listdir("output_url"):
            if os.path.isdir(os.path.join("output_url", item)):
                print(f"   📂 {item}")

    # Revisar el directorio output_files
    if os.path.exists("output_files"):
        print("✅ Resultados de la descarga de presentaciones:")
        for item in os.listdir("output_files"):
            if os.path.isdir(os.path.join("output_files", item)):
                print(f"   📂 {item}")

    print("\n📝 Archivos de log:")
    if os.path.exists("slideshare_scraper.log"):
        print("   📄 slideshare_scraper.log - log de extracción de URLs")
    if os.path.exists("slideshare_downloader.log"):
        print("   📄 slideshare_downloader.log - log de descarga de presentaciones")


def main():
    """Función principal"""
    print_header()

    # Comprobar requisitos del sistema
    if not check_requirements():
        print("\n❌ Falló la comprobación de requisitos; resuelva los problemas anteriores e inténtelo de nuevo")
        return

    # Preguntar si se instalan las dependencias
    install_deps = input("\n📦 ¿Desea instalar/actualizar las dependencias? (y/n, predeterminado y): ").strip().lower()
    if install_deps != "n":
        if not install_dependencies():
            print("\n❌ Falló la instalación de dependencias; ejecute manualmente: pip install -r requirements.txt")
            return

    # Obtener la configuración del usuario
    params = get_user_preferences()

    # Confirmar la configuración
    print(f"\n📋 Su configuración:")
    print(f"   Categoría: {params['category']}")
    print(f"   Sección: {params['section']}")
    print(f"   Cantidad: {params['num']}")
    print(f"   Modo: {'navegador visible' if not params['headless'] else 'sin interfaz (headless)'}")

    confirm = input("\n¿Confirmar e iniciar? (y/n): ").strip().lower()
    if confirm != "y":
        print("👋 Ejecución cancelada")
        return

    print(f"\n🕐 Hora de inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        # Ejecutar el paso 1
        if run_step1(params):
            # Ejecutar el paso 2
            if run_step2(params):
                print(f"\n🎉 ¡Flujo de trabajo completo ejecutado con éxito!")
                show_results()
            else:
                print(f"\n⚠️ Falló el paso 2, pero los resultados del paso 1 se guardaron")
                print("Puede ejecutarlo manualmente más tarde: python 2_download_slide.py --from-latest")
        else:
            print(f"\n⚠️ Falló el paso 1; revise la conexión y la configuración del navegador")

    except KeyboardInterrupt:
        print("\n⏹️ Ejecución interrumpida por el usuario")
    except Exception as e:
        print(f"\n❌ Ocurrió un error durante la ejecución: {e}")

    print(f"\n🕐 Hora de fin: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("\n📚 Para más información consulte:")
    print("   - README.md - guía de uso completa")
    print("   - examples.py - ejemplos de uso detallados")


if __name__ == "__main__":
    main()
