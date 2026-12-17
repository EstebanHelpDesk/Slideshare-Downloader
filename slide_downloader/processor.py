"""
Herramienta de descarga de presentaciones de SlideShare - Módulo de procesamiento de resultados

Se encarga de procesar los resultados de la descarga y mostrar el resumen.
"""

import sys


class ResultProcessor:
    """Procesador de resultados de descarga"""

    def __init__(self, slideshare_downloader):
        """Inicializa el procesador de resultados

        Args:
            slideshare_downloader: instancia de SlideShareDownloader
        """
        self.downloader = slideshare_downloader

    def process_results(self, results):
        """Procesa los resultados de la descarga

        Args:
            results: diccionario con los resultados de la descarga
        """
        # Comprobar que el resultado es válido
        if not self._validate_results(results):
            return

        # Comprobar errores
        if self._check_errors(results):
            return

        # Mostrar resumen
        self._display_summary(results)

        # Comprobar descargas fallidas
        self._check_failed_downloads(results)

        print("\n🎉 ¡Descarga completada!")

    def _validate_results(self, results):
        """Comprueba que el resultado es válido

        Args:
            results: diccionario con los resultados de la descarga

        Returns:
            bool: si el resultado es válido
        """
        if results is None:
            print("❌ Error: la operación de descarga no se ejecutó")
            sys.exit(1)

        return True

    def _check_errors(self, results):
        """Comprueba errores

        Args:
            results: diccionario con los resultados de la descarga

        Returns:
            bool: si hubo errores
        """
        if "error" in results:
            print(f"❌ Error: {results['error']}")
            sys.exit(1)

        return False

    def _display_summary(self, results):
        """Muestra el resumen

        Args:
            results: diccionario con los resultados de la descarga
        """
        self.downloader.print_summary(results)

    def _check_failed_downloads(self, results):
        """Comprueba las descargas fallidas

        Args:
            results: diccionario con los resultados de la descarga
        """
        # Comprobar si hubo descargas fallidas
        if "total_summary" in results:
            failed = results["total_summary"].get("failed_downloads", 0)
        else:
            failed = results.get("summary", {}).get("failed_downloads", 0)

        if failed > 0:
            print(f"\n⚠️  Fallaron {failed} presentaciones; revise el archivo de log slideshare_downloader.log")
