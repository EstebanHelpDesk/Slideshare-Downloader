"""
Herramienta de descarga de presentaciones de SlideShare - Módulo de lógica de descarga

Se encarga de ejecutar las operaciones de descarga propiamente dichas.
"""

import os
import sys


class SlideDownloader:
    """Descargador de presentaciones"""

    def __init__(self, slideshare_downloader):
        """Inicializa el descargador

        Args:
            slideshare_downloader: instancia de SlideShareDownloader
        """
        self.downloader = slideshare_downloader

    def execute_download(self, args):
        """Ejecuta la operación de descarga

        Args:
            args: argumentos de línea de comandos ya analizados

        Returns:
            dict: resultado de la descarga
        """
        # Elegir la forma de descarga según los argumentos
        if args.csv_file:
            return self._download_from_csv_file(args)
        elif args.folder:
            return self._download_from_folder(args)
        elif args.from_latest:
            return self._download_from_latest(args)
        else:
            # En teoría esto no debería ocurrir, porque la validación de argumentos garantiza que se elija al menos una opción
            print("❌ Error: no se especificó una fuente de descarga válida")
            sys.exit(1)

    def _download_from_csv_file(self, args):
        """Descarga desde un archivo CSV

        Args:
            args: argumentos de línea de comandos ya analizados

        Returns:
            dict: resultado de la descarga
        """
        print(f"📄 Descargando desde el archivo CSV: {args.csv_file}")

        # Si no se indicó directorio de salida, se crea automáticamente el directorio con marca de tiempo correspondiente a la ruta del CSV
        output_dir = args.output_dir
        if not output_dir:
            # Extraer de la ruta del CSV el nombre del directorio con marca de tiempo y el nombre del archivo CSV
            csv_path = os.path.normpath(args.csv_file)
            path_parts = csv_path.split(os.sep)

            # Buscar el directorio con marca de tiempo que sigue a output_url
            timestamp_dir = None
            csv_filename = None
            for i, part in enumerate(path_parts):
                if part == "output_url" and i + 1 < len(path_parts):
                    timestamp_dir = path_parts[i + 1]
                    # Obtener el nombre del archivo CSV (sin la extensión .csv)
                    if i + 2 < len(path_parts):
                        csv_filename = os.path.splitext(path_parts[i + 2])[0]
                    break

            if timestamp_dir:
                if csv_filename:
                    # Crear: output_files/directorio_con_marca_de_tiempo/nombre_del_CSV/
                    output_dir = os.path.join("output_files", timestamp_dir, csv_filename)
                    print(f"📁 Directorio de salida asignado automáticamente: {output_dir}")
                else:
                    # Solo el directorio con marca de tiempo
                    output_dir = os.path.join("output_files", timestamp_dir)
                    print(f"📁 Directorio de salida asignado automáticamente: {output_dir}")
            else:
                output_dir = "output_files"
                print(f"📁 Usando el directorio de salida predeterminado: {output_dir}")

        return self.downloader.download_from_csv_file(args.csv_file, output_dir)

    def _download_from_folder(self, args):
        """Descarga desde un directorio con marca de tiempo

        Args:
            args: argumentos de línea de comandos ya analizados

        Returns:
            dict: resultado de la descarga
        """
        folder_path = os.path.join("output_url", args.folder)
        print(f"📁 Descargando desde el directorio con marca de tiempo: {args.folder}")

        if args.category:
            print(f"🏷️  Filtro de categoría: {args.category}")
        if args.section:
            print(f"📋 Filtro de sección: {args.section}")

        # Crear el directorio de salida correspondiente
        output_dir = args.output_dir or os.path.join("output_files", args.folder)

        return self.downloader.download_from_directory(
            folder_path,
            output_dir,
            file_pattern="*.csv",
            category_filter=args.category,
            section_filter=args.section
        )

    def _download_from_latest(self, args):
        """Descarga desde el directorio más reciente de output_url

        Args:
            args: argumentos de línea de comandos ya analizados

        Returns:
            dict: resultado de la descarga
        """
        print("📅 Descargando desde el directorio más reciente de output_url")

        if args.category:
            print(f"🏷️  Filtro de categoría: {args.category}")
        if args.section:
            print(f"📋 Filtro de sección: {args.section}")

        return self.downloader.download_from_url_directory(
            "output_url",
            category_filter=args.category,
            section_filter=args.section
        )
