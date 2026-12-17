"""
Herramienta de descarga de presentaciones de SlideShare - Módulo de validación de argumentos

Se encarga de verificar que los argumentos de línea de comandos sean válidos.
"""

import os


class ArgumentValidator:
    """Validador de argumentos de línea de comandos"""

    def validate(self, args):
        """Valida los argumentos de línea de comandos

        Args:
            args: argumentos de línea de comandos ya analizados

        Returns:
            bool: si la validación fue exitosa
        """
        # Comprobar que los archivos/directorios existen
        if not self._validate_file_existence(args):
            return False

        # Comprobar las opciones de filtrado
        if not self._validate_filter_options(args):
            return False

        return True

    def _validate_file_existence(self, args):
        """Comprueba que los archivos y directorios existen

        Args:
            args: argumentos de línea de comandos ya analizados

        Returns:
            bool: si la validación fue exitosa
        """
        # Comprobar el archivo CSV
        if args.csv_file and not os.path.exists(args.csv_file):
            print(f"Error: el archivo CSV no existe: {args.csv_file}")
            return False

        # Comprobar el directorio con marca de tiempo
        if args.folder:
            folder_path = os.path.join("output_url", args.folder)
            if not os.path.exists(folder_path):
                print(f"Error: el directorio con marca de tiempo no existe: {folder_path}")
                self._list_available_directories()
                return False

        # Comprobar el directorio output_url
        if args.from_latest and not os.path.exists("output_url"):
            print("Error: el directorio output_url no existe; ejecute primero el extractor para recolectar URLs")
            return False

        return True

    def _validate_filter_options(self, args):
        """Valida las opciones de filtrado

        Args:
            args: argumentos de línea de comandos ya analizados

        Returns:
            bool: si la validación fue exitosa
        """
        # Comprobar que los filtros se usan junto con la opción de origen correcta
        if (args.category or args.section) and not (args.from_latest or args.folder):
            print("Error: las opciones --category y --section solo pueden usarse con --from-latest o --folder")
            return False

        return True

    def _list_available_directories(self):
        """Lista los directorios disponibles"""
        print("Directorios disponibles:")
        if os.path.exists("output_url"):
            for item in os.listdir("output_url"):
                if os.path.isdir(os.path.join("output_url", item)):
                    print(f"  - {item}")
        else:
            print("  No hay directorios disponibles")
