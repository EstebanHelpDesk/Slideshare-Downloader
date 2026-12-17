#!/usr/bin/env python3
"""
Descargador de presentaciones de SlideShare

Descarga todas las imágenes de diapositivas de cada presentación según los enlaces del archivo CSV.
"""

import os
import re
import csv
import time
import requests
import random
from urllib.parse import urlparse, urljoin
from typing import List, Dict, Optional
import logging
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image
import io

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager

from config import get_environment_config
from .constants import OUTPUT_BASE_DIR


class SlideShareDownloader:
    """Descargador de imágenes de presentaciones de SlideShare"""

    def __init__(self, headless: bool = True, download_delay: float = 1.0,
                 max_retries: int = 3, parallel_workers: int = 1,
                 environment: str = "development"):
        """
        Inicializa el descargador

        Args:
            headless: si se usa modo sin interfaz
            download_delay: intervalo entre descargas (segundos)
            max_retries: número máximo de reintentos
            parallel_workers: número de hilos de trabajo en paralelo (predeterminado: 1)
            environment: entorno de configuración
        """
        self.config = get_environment_config(environment)
        self.headless = headless
        self.download_delay = download_delay
        self.max_retries = max_retries
        self.parallel_workers = parallel_workers

        # Relacionado con WebDriver
        self.driver = None
        self.wait = None

        # Estadísticas
        self.stats = {
            "total_presentations": 0,
            "successful_downloads": 0,
            "failed_downloads": 0,
            "total_slides": 0,
            "start_time": None,
            "end_time": None
        }

        # Configurar el log
        self._setup_logging()

        # Crear el directorio de salida
        self.output_base = "output_files"
        self._ensure_directory_exists(self.output_base)

    def _setup_logging(self):
        """Configura el sistema de log"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('slideshare_downloader.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def _ensure_directory_exists(self, directory: str):
        """Asegura que el directorio exista"""
        Path(directory).mkdir(parents=True, exist_ok=True)

    def setup_driver(self):
        """Configura el WebDriver"""
        try:
            chrome_options = Options()

            if self.headless:
                chrome_options.add_argument("--headless")

            # Opciones básicas
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

            # Crear el WebDriver
            try:
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
            except WebDriverException as e:
                if "cannot find Chrome binary" in str(e):
                    self.logger.info("Chrome no está disponible, intentando con Edge...")
                    edge_options = EdgeOptions()
                    if self.headless:
                        edge_options.add_argument("--headless")
                    edge_options.add_argument("--disable-dev-shm-usage")

                    edge_service = EdgeService(EdgeChromiumDriverManager().install())
                    self.driver = webdriver.Edge(service=edge_service, options=edge_options)
                else:
                    raise e

            # Establecer los tiempos máximos de espera
            self.driver.set_page_load_timeout(60)
            self.wait = WebDriverWait(self.driver, 30)

            self.logger.info("WebDriver configurado")

        except Exception as e:
            self.logger.error(f"Error al configurar WebDriver: {e}")
            raise

    def _sanitize_filename(self, filename: str) -> str:
        """Limpia el nombre de archivo eliminando caracteres no válidos"""
        if not filename:
            return "unknown"

        # Eliminar o reemplazar caracteres no válidos (incluidas comillas simples y otros caracteres especiales)
        filename = re.sub(r'[<>:"/\\|?*\'`]', '_', filename)

        # Eliminar espacios sobrantes y caracteres especiales
        filename = re.sub(r'\s+', ' ', filename).strip()
        filename = re.sub(r'[._\-\s]+$', '', filename)  # Quitar puntos, guiones bajos, guiones y espacios al final
        filename = re.sub(r'^[._\-\s]+', '', filename)  # Quitar puntos, guiones bajos, guiones y espacios al inicio

        # Limitar la longitud (por el límite de rutas de Windows, se usa una longitud conservadora)
        max_length = 40  # Reducido a 40 caracteres para dejar más espacio a la ruta completa
        if len(filename) > max_length:
            # Recorte inteligente: intentar cortar en un límite de palabra
            words = filename.split()
            truncated = ""
            for word in words:
                if len(truncated + " " + word) <= max_length:
                    truncated = (truncated + " " + word).strip()
                else:
                    break

            if truncated:
                filename = truncated
            else:
                # Si una sola palabra ya es demasiado larga, cortar directamente
                filename = filename[:max_length]

        # Asegurar que no quede vacío
        if not filename:
            filename = "unknown"

        return filename

    def _extract_title_from_url(self, url: str) -> str:
        """Extrae el título a partir de la URL"""
        try:
            # El formato de URL de SlideShare suele ser /usuario/titulo-slug
            path = urlparse(url).path
            parts = path.strip('/').split('/')
            if len(parts) >= 2:
                title_slug = parts[-1]
                # Convertir el slug en un título legible
                title = title_slug.replace('-', ' ').title()
                return self._sanitize_filename(title)
        except Exception as e:
            self.logger.warning(f"No se pudo extraer el título de la URL: {e}")

        # Alternativa: usar la última parte de la URL
        return self._sanitize_filename(url.split('/')[-1] or "unknown_presentation")

    def _get_presentation_title(self, url: str) -> str:
        """Obtiene el título de la presentación"""
        try:
            self.driver.get(url)
            time.sleep(3)

            # Probar varios selectores de título
            title_selectors = [
                'h1[data-cy="presentation-title"]',
                'h1.slideshow-title',
                'h1',
                '.presentation-title',
                '[data-testid="presentation-title"]'
            ]

            for selector in title_selectors:
                try:
                    title_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    title = title_element.text.strip()
                    if title:
                        return self._sanitize_filename(title)
                except NoSuchElementException:
                    continue

            # Si no se encuentra ninguno, extraerlo de la URL
            return self._extract_title_from_url(url)

        except Exception as e:
            self.logger.warning(f"No se pudo obtener el título, se usará el de la URL: {e}")
            return self._extract_title_from_url(url)

    def _extract_slide_images(self, url: str) -> List[Dict[str, str]]:
        """Extrae todas las imágenes de diapositivas de la presentación"""
        try:
            self.driver.get(url)
            time.sleep(5)  # Esperar a que cargue la página

            # Esperar a que cargue el contenedor de diapositivas
            try:
                self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '.vertical-slide-image')))
            except TimeoutException:
                self.logger.warning("Se agotó el tiempo de carga del contenedor de diapositivas")
                return []

            # Extraer todas las imágenes de diapositivas
            slide_images = []
            img_elements = self.driver.find_elements(By.CSS_SELECTOR, '.vertical-slide-image')

            self.logger.info(f"Se encontraron {len(img_elements)} diapositivas")

            for i, img_element in enumerate(img_elements, 1):
                try:
                    # Obtener la URL de la imagen de mayor resolución
                    img_url = self._get_best_quality_image_url(img_element)
                    if img_url:
                        slide_images.append({
                            "slide_number": i,
                            "image_url": img_url,
                            "alt_text": img_element.get_attribute("alt") or f"Slide {i}"
                        })
                except Exception as e:
                    self.logger.warning(f"Error al extraer la diapositiva {i}: {e}")
                    continue

            return slide_images

        except Exception as e:
            self.logger.error(f"Error al extraer las imágenes de diapositivas: {e}")
            return []

    def _get_best_quality_image_url(self, img_element) -> Optional[str]:
        """Obtiene la URL de la imagen de mejor calidad"""
        try:
            # Intentar obtener la imagen de mayor resolución desde srcset
            srcset = img_element.get_attribute("srcset")
            if srcset:
                # Analizar srcset y elegir el tamaño más grande
                sources = []
                for source in srcset.split(','):
                    parts = source.strip().split()
                    if len(parts) >= 2:
                        url = parts[0]
                        width_str = parts[1]
                        if width_str.endswith('w'):
                            try:
                                width = int(width_str[:-1])
                                sources.append((url, width))
                            except ValueError:
                                continue

                if sources:
                    # Elegir la imagen de mayor ancho
                    best_source = max(sources, key=lambda x: x[1])
                    return best_source[0]

            # Alternativa: usar el atributo src
            return img_element.get_attribute("src")

        except Exception as e:
            self.logger.warning(f"Error al obtener la URL de la imagen: {e}")
            return None

    def _download_image(self, image_url: str, save_path: str) -> bool:
        """Descarga una imagen y la convierte a formato JPEG"""
        # Asegurar que el directorio existe
        try:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
        except Exception as e:
            self.logger.error(f"Error al crear el directorio: {e}")
            return False

        # Comprobar la longitud de la ruta
        if len(save_path) > 250:
            self.logger.warning(f"La ruta del archivo es demasiado larga y podría fallar la descarga: {save_path}")

        for attempt in range(self.max_retries):
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Referer': 'https://www.slideshare.net/'
                }

                response = requests.get(image_url, headers=headers, timeout=30)
                response.raise_for_status()

                # Detectar el formato de la imagen y convertirla a JPEG
                try:
                    # Abrir la imagen con PIL
                    image = Image.open(io.BytesIO(response.content))

                    # Si está en modo RGBA (con transparencia), convertir a RGB
                    if image.mode in ('RGBA', 'LA', 'P'):
                        # Crear un fondo blanco
                        background = Image.new('RGB', image.size, (255, 255, 255))
                        if image.mode == 'P':
                            image = image.convert('RGBA')
                        background.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
                        image = background
                    elif image.mode != 'RGB':
                        image = image.convert('RGB')

                    # Asegurar que la extensión sea .jpg
                    if not save_path.lower().endswith('.jpg'):
                        save_path = save_path.rsplit('.', 1)[0] + '.jpg'

                    # Guardar como JPEG de alta calidad
                    image.save(save_path, 'JPEG', quality=95, optimize=True)

                    self.logger.debug(f"Imagen descargada y convertida: {save_path}")
                    return True

                except Exception as img_error:
                    # Si falla el procesamiento con PIL, intentar guardar el archivo original
                    self.logger.warning(f"Falló la conversión de la imagen, se guardará el original: {img_error}")

                    # Elegir la extensión según el tipo de contenido
                    content_type = response.headers.get('content-type', '').lower()
                    if 'webp' in content_type:
                        save_path = save_path.rsplit('.', 1)[0] + '.webp'
                    elif 'png' in content_type:
                        save_path = save_path.rsplit('.', 1)[0] + '.png'

                    with open(save_path, 'wb') as f:
                        f.write(response.content)

                    self.logger.debug(f"Imagen descargada en su formato original: {save_path}")
                    return True

            except (OSError, IOError) as e:
                # Error del sistema de archivos, normalmente un problema de ruta
                if "No such file or directory" in str(e) or "cannot find the path" in str(e):
                    self.logger.error(f"Error en la ruta del archivo: {save_path}")
                    self.logger.error(f"Detalle del error: {e}")
                    return False
                else:
                    self.logger.warning(f"Error del sistema de archivos (intento {attempt + 1}/{self.max_retries}): {e}")
            except Exception as e:
                self.logger.warning(f"Falló la descarga de la imagen (intento {attempt + 1}/{self.max_retries}): {e}")

            if attempt < self.max_retries - 1:
                time.sleep(2 ** attempt)  # Espera exponencial

        return False

    def _download_presentation(self, url: str, title: str, output_dir: str, csv_index: Optional[int] = None) -> Dict:
        """Descarga todas las diapositivas de una presentación"""
        result = {
            "url": url,
            "title": title,
            "success": False,
            "slides_downloaded": 0,
            "total_slides": 0,
            "error": None,
            "output_path": None
        }

        try:
            self.logger.info(f"Iniciando descarga de la presentación: {title}")

            # Obtener el título de la presentación (si no se proporcionó)
            if not title or title == "unknown":
                title = self._get_presentation_title(url)

            # Crear el directorio de la presentación, evitando rutas demasiado largas
            sanitized_title = self._sanitize_filename(title)

            # Si hay número de CSV, añadirlo como prefijo
            if csv_index is not None:
                dir_name = f"{csv_index:03d}_{sanitized_title}"
            else:
                dir_name = sanitized_title

            presentation_dir = os.path.join(output_dir, dir_name)

            # Comprobar la longitud total de la ruta (el límite de Windows es de unos 260 caracteres)
            if len(presentation_dir) > 200:  # Estimación conservadora, deja espacio para el nombre de archivo
                # Acortar aún más el nombre del directorio
                short_title = sanitized_title[:20] + "_" + str(hash(title) % 10000)
                if csv_index is not None:
                    short_dir_name = f"{csv_index:03d}_{short_title}"
                else:
                    short_dir_name = short_title
                presentation_dir = os.path.join(output_dir, short_dir_name)
                self.logger.warning(f"Ruta demasiado larga, se acortó el nombre del directorio: {dir_name} -> {short_dir_name}")

            self._ensure_directory_exists(presentation_dir)
            result["output_path"] = presentation_dir

            # Extraer todas las imágenes de diapositivas
            slide_images = self._extract_slide_images(url)
            result["total_slides"] = len(slide_images)

            if not slide_images:
                result["error"] = "No se encontraron imágenes de diapositivas"
                return result

            # Descargar cada diapositiva
            successful_downloads = 0
            for slide_info in slide_images:
                slide_num = slide_info["slide_number"]
                image_url = slide_info["image_url"]

                # Generar el nombre de archivo: titulo_numero.jpg, evitando que sea demasiado largo
                base_filename = self._sanitize_filename(title)
                # Limitar aún más la longitud, dejando espacio para el número y la extensión
                if len(base_filename) > 30:
                    base_filename = base_filename[:30]
                filename = f"{base_filename}_{slide_num:03d}.jpg"
                save_path = os.path.join(presentation_dir, filename)

                # Comprobación final de la longitud de la ruta completa
                if len(save_path) > 250:  # Límite de rutas de Windows
                    # Usar un nombre de archivo más corto
                    short_filename = f"slide_{slide_num:03d}.jpg"
                    save_path = os.path.join(presentation_dir, short_filename)
                    self.logger.debug(f"Ruta demasiado larga, se usa un nombre simplificado: {short_filename}")

                # Si el archivo ya existe, omitirlo
                if os.path.exists(save_path):
                    self.logger.debug(f"El archivo ya existe, se omite: {filename}")
                    successful_downloads += 1
                    continue

                # Descargar la imagen
                if self._download_image(image_url, save_path):
                    successful_downloads += 1
                    self.stats["total_slides"] += 1

                # Pausa entre descargas
                time.sleep(self.download_delay)

            result["slides_downloaded"] = successful_downloads
            result["success"] = successful_downloads > 0

            if result["success"]:
                self.logger.info(f"Presentación descargada: {title} ({successful_downloads}/{len(slide_images)} diapositivas)")
            else:
                result["error"] = "Fallaron todas las diapositivas"

        except Exception as e:
            result["error"] = str(e)
            self.logger.error(f"Error al descargar la presentación: {e}")

        return result

    def download_from_csv_file(self, csv_file_path: str, output_dir: Optional[str] = None) -> Dict:
        """Descarga presentaciones desde un archivo CSV (admite procesamiento en paralelo)"""
        if output_dir is None:
            output_dir = self.output_base

        self._ensure_directory_exists(output_dir)

        results = {
            "csv_file": csv_file_path,
            "output_directory": output_dir,
            "presentations": [],
            "summary": {
                "total_presentations": 0,
                "successful_downloads": 0,
                "failed_downloads": 0,
                "total_slides": 0
            }
        }

        try:
            # Leer el archivo CSV
            with open(csv_file_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                presentations = list(reader)

            if not presentations:
                self.logger.warning(f"El archivo CSV está vacío: {csv_file_path}")
                return results

            self.logger.info(f"Se leyeron {len(presentations)} presentaciones de {csv_file_path}")
            self.logger.info(f"Usando {self.parallel_workers} hilos de trabajo en paralelo")
            results["summary"]["total_presentations"] = len(presentations)

            if self.parallel_workers == 1:
                # Modo de un solo hilo (lógica original)
                self.setup_driver()

                for i, presentation in enumerate(presentations, 1):
                    url = presentation.get("Enlace", "").strip()
                    title = presentation.get("Título", "").strip()

                    if not url:
                        self.logger.warning(f"Al elemento {i} le falta la URL, se omite")
                        continue

                    self.logger.info(f"Procesando la presentación {i}/{len(presentations)}: {title}")

                    download_result = self._download_presentation(url, title, output_dir, csv_index=i)
                    results["presentations"].append(download_result)

                    if download_result["success"]:
                        results["summary"]["successful_downloads"] += 1
                        results["summary"]["total_slides"] += download_result["slides_downloaded"]
                    else:
                        results["summary"]["failed_downloads"] += 1

                    self.logger.info(f"Progreso: {i}/{len(presentations)} completadas")

                if self.driver:
                    self.driver.quit()
                    self.logger.info("WebDriver cerrado")

            else:
                # Modo multihilo en paralelo
                tasks = []
                for i, presentation in enumerate(presentations, 1):
                    url = presentation.get("Enlace", "").strip()
                    title = presentation.get("Título", "").strip()

                    if not url:
                        self.logger.warning(f"Al elemento {i} le falta la URL, se omite")
                        continue

                    tasks.append({
                        "task_id": i,
                        "url": url,
                        "title": title,
                        "output_dir": output_dir,
                        "worker_id": None  # Se asignará durante la ejecución
                    })

                # Ejecutar la descarga en paralelo
                start_time = time.time()
                with ThreadPoolExecutor(max_workers=self.parallel_workers) as executor:
                    # Asignar un ID de hilo de trabajo a cada tarea
                    for i, task in enumerate(tasks):
                        task["worker_id"] = (i % self.parallel_workers) + 1

                    # Enviar todas las tareas
                    future_to_task = {
                        executor.submit(self._download_presentation_worker, task): task
                        for task in tasks
                    }

                    # Recoger los resultados
                    completed = 0
                    for future in as_completed(future_to_task):
                        try:
                            download_result = future.result()
                            results["presentations"].append(download_result)

                            if download_result["success"]:
                                results["summary"]["successful_downloads"] += 1
                                results["summary"]["total_slides"] += download_result["slides_downloaded"]
                            else:
                                results["summary"]["failed_downloads"] += 1

                            completed += 1
                            elapsed_time = time.time() - start_time
                            self.logger.info(f"Progreso: {completed}/{len(tasks)} completadas | Tiempo: {elapsed_time:.1f}s")

                        except Exception as e:
                            task = future_to_task[future]
                            self.logger.error(f"Falló la tarea {task['task_id']}: {e}")
                            results["presentations"].append({
                                "task_id": task["task_id"],
                                "url": task["url"],
                                "title": task["title"],
                                "success": False,
                                "error": f"Excepción en el hilo: {e}",
                                "slides_downloaded": 0,
                                "total_slides": 0
                            })
                            results["summary"]["failed_downloads"] += 1

        except Exception as e:
            self.logger.error(f"Error al procesar el archivo CSV: {e}")
            results["error"] = str(e)

        return results

    def _download_presentation_worker(self, task_info: Dict) -> Dict:
        """
        Hilo de trabajo en paralelo: descarga una presentación

        Args:
            task_info: diccionario con la información de la tarea

        Returns:
            diccionario con el resultado de la descarga
        """
        url = task_info["url"]
        title = task_info["title"]
        output_dir = task_info["output_dir"]
        worker_id = task_info["worker_id"]
        task_id = task_info["task_id"]

        result = {
            "worker_id": worker_id,
            "task_id": task_id,
            "url": url,
            "title": title,
            "success": False,
            "slides_downloaded": 0,
            "total_slides": 0,
            "error": None,
            "output_path": None
        }

        # Crear un WebDriver independiente para cada hilo de trabajo
        driver = None
        try:
            # Retraso de arranque, para no abrir demasiados navegadores a la vez
            startup_delay = random.uniform(0, 3)
            time.sleep(startup_delay)

            self.logger.info(f"[Hilo {worker_id}] Iniciando descarga de la presentación: {title}")

            # Configurar un WebDriver independiente
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument("--headless")

            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

            try:
                service = Service(ChromeDriverManager().install())
                driver = webdriver.Chrome(service=service, options=chrome_options)
            except WebDriverException as e:
                if "cannot find Chrome binary" in str(e):
                    edge_options = EdgeOptions()
                    if self.headless:
                        edge_options.add_argument("--headless")
                    edge_options.add_argument("--disable-dev-shm-usage")

                    edge_service = EdgeService(EdgeChromiumDriverManager().install())
                    driver = webdriver.Edge(service=edge_service, options=edge_options)
                else:
                    raise e

            driver.set_page_load_timeout(60)
            wait = WebDriverWait(driver, 30)

            # Obtener el título de la presentación (si no se proporcionó)
            if not title or title == "unknown":
                driver.get(url)
                time.sleep(3)

                title_selectors = [
                    'h1[data-cy="presentation-title"]',
                    'h1.slideshow-title',
                    'h1',
                    '.presentation-title',
                    '[data-testid="presentation-title"]'
                ]

                for selector in title_selectors:
                    try:
                        title_element = driver.find_element(By.CSS_SELECTOR, selector)
                        title = title_element.text.strip()
                        if title:
                            title = self._sanitize_filename(title)
                            break
                    except NoSuchElementException:
                        continue

                if not title:
                    title = self._extract_title_from_url(url)

            # Crear el directorio de la presentación, evitando rutas demasiado largas
            sanitized_title = self._sanitize_filename(title)

            # Añadir el número del CSV como prefijo
            dir_name = f"{task_id:03d}_{sanitized_title}"
            presentation_dir = os.path.join(output_dir, dir_name)

            # Comprobar la longitud total de la ruta
            if len(presentation_dir) > 200:
                short_title = sanitized_title[:20] + "_" + str(hash(title) % 10000)
                short_dir_name = f"{task_id:03d}_{short_title}"
                presentation_dir = os.path.join(output_dir, short_dir_name)
                self.logger.warning(f"[Hilo {worker_id}] Ruta demasiado larga, se acortó el nombre del directorio: {dir_name} -> {short_dir_name}")

            self._ensure_directory_exists(presentation_dir)
            result["output_path"] = presentation_dir

            # Extraer todas las imágenes de diapositivas
            driver.get(url)
            time.sleep(5)

            try:
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '.vertical-slide-image')))
            except TimeoutException:
                result["error"] = "Se agotó el tiempo de carga del contenedor de diapositivas"
                return result

            img_elements = driver.find_elements(By.CSS_SELECTOR, '.vertical-slide-image')
            result["total_slides"] = len(img_elements)

            if not img_elements:
                result["error"] = "No se encontraron imágenes de diapositivas"
                return result

            self.logger.info(f"[Hilo {worker_id}] Se encontraron {len(img_elements)} diapositivas")

            # Descargar cada diapositiva
            successful_downloads = 0
            for i, img_element in enumerate(img_elements, 1):
                try:
                    img_url = self._get_best_quality_image_url(img_element)
                    if img_url:
                        # Generar el nombre de archivo, evitando que sea demasiado largo
                        base_filename = self._sanitize_filename(title)
                        if len(base_filename) > 30:
                            base_filename = base_filename[:30]
                        filename = f"{base_filename}_{i:03d}.jpg"
                        save_path = os.path.join(presentation_dir, filename)

                        # Comprobar la longitud de la ruta completa
                        if len(save_path) > 250:
                            short_filename = f"slide_{i:03d}.jpg"
                            save_path = os.path.join(presentation_dir, short_filename)

                        if os.path.exists(save_path):
                            successful_downloads += 1
                            continue

                        if self._download_image(img_url, save_path):
                            successful_downloads += 1

                        time.sleep(self.download_delay)

                except Exception as e:
                    self.logger.warning(f"[Hilo {worker_id}] Error al extraer la diapositiva {i}: {e}")
                    continue

            result["slides_downloaded"] = successful_downloads
            result["success"] = successful_downloads > 0

            if result["success"]:
                self.logger.info(f"[Hilo {worker_id}] Presentación descargada: {title} ({successful_downloads}/{len(img_elements)} diapositivas)")
            else:
                result["error"] = "Fallaron todas las diapositivas"

        except Exception as e:
            result["error"] = str(e)
            self.logger.error(f"[Hilo {worker_id}] Error al descargar la presentación: {e}")

        finally:
            if driver:
                driver.quit()

        return result

    def download_from_directory(self, input_directory: str, output_dir: Optional[str] = None,
                               file_pattern: str = "*.csv", category_filter: Optional[str] = None,
                               section_filter: Optional[str] = None) -> Dict:
        """Descarga presentaciones de todos los archivos CSV de un directorio"""
        if output_dir is None:
            output_dir = self.output_base

        self._ensure_directory_exists(output_dir)

        # Buscar todos los archivos CSV
        input_path = Path(input_directory)
        all_csv_files = list(input_path.glob(file_pattern))

        # Aplicar los filtros
        csv_files = []
        for csv_file in all_csv_files:
            filename = csv_file.stem

            # Aplicar el filtro de categoría
            if category_filter and category_filter.lower() not in filename.lower():
                continue
            # Aplicar el filtro de sección
            if section_filter and section_filter.lower() not in filename.lower():
                continue

            csv_files.append(csv_file)

        if not csv_files:
            if category_filter or section_filter:
                self.logger.warning(f"No se encontraron archivos CSV que cumplan los filtros en {input_directory}")
                return {"error": f"No se encontraron archivos CSV que cumplan los filtros (categoría: {category_filter}, sección: {section_filter})"}
            else:
                self.logger.warning(f"No se encontraron archivos CSV en {input_directory}")
                return {"error": "No se encontraron archivos CSV"}

        self.logger.info(f"Se encontraron {len(csv_files)} archivos CSV")

        all_results = {
            "input_directory": input_directory,
            "output_directory": output_dir,
            "csv_files": [],
            "total_summary": {
                "total_csv_files": len(csv_files),
                "total_presentations": 0,
                "successful_downloads": 0,
                "failed_downloads": 0,
                "total_slides": 0
            }
        }

        # Procesar cada archivo CSV
        for csv_file in csv_files:
            self.logger.info(f"Procesando el archivo CSV: {csv_file.name}")

            # Crear un subdirectorio para cada archivo CSV
            csv_output_dir = os.path.join(output_dir, csv_file.stem)

            # Descargar todas las presentaciones de ese archivo CSV
            file_results = self.download_from_csv_file(str(csv_file), csv_output_dir)
            all_results["csv_files"].append(file_results)

            # Acumular estadísticas
            summary = file_results.get("summary", {})
            all_results["total_summary"]["total_presentations"] += summary.get("total_presentations", 0)
            all_results["total_summary"]["successful_downloads"] += summary.get("successful_downloads", 0)
            all_results["total_summary"]["failed_downloads"] += summary.get("failed_downloads", 0)
            all_results["total_summary"]["total_slides"] += summary.get("total_slides", 0)

        return all_results

    def download_from_url_directory(self, url_directory: str,
                                   category_filter: Optional[str] = None,
                                   section_filter: Optional[str] = None) -> Dict:
        """
        Descarga presentaciones desde el directorio output_url

        Args:
            url_directory: ruta del directorio output_url
            category_filter: filtro de categoría (opcional)
            section_filter: filtro de sección (opcional)
        """
        url_path = Path(url_directory)
        if not url_path.exists():
            return {"error": f"El directorio no existe: {url_directory}"}

        # Buscar todos los directorios con marca de tiempo
        timestamp_dirs = [d for d in url_path.iterdir() if d.is_dir()]

        if not timestamp_dirs:
            return {"error": f"No se encontraron directorios con marca de tiempo en {url_directory}"}

        # Elegir el directorio más reciente
        latest_dir = max(timestamp_dirs, key=lambda x: x.stat().st_mtime)
        self.logger.info(f"Usando el directorio de URLs más reciente: {latest_dir.name}")

        # Buscar los archivos CSV que cumplan las condiciones
        csv_files = []
        for csv_file in latest_dir.glob("*.csv"):
            filename = csv_file.stem

            # Aplicar los filtros
            if category_filter and category_filter.lower() not in filename.lower():
                continue
            if section_filter and section_filter.lower() not in filename.lower():
                continue

            csv_files.append(csv_file)

        if not csv_files:
            return {"error": "No se encontraron archivos CSV que cumplan las condiciones"}

        self.logger.info(f"Se encontraron {len(csv_files)} archivos CSV que cumplen las condiciones")

        # Crear el directorio de salida correspondiente
        output_dir = os.path.join(self.output_base, latest_dir.name)

        # Descargar todas las presentaciones que cumplan las condiciones
        return self.download_from_directory(str(latest_dir), output_dir, "*.csv")

    def print_summary(self, results: Dict):
        """Muestra el resumen de la descarga"""
        print("\n" + "="*70)
        print("📥 Resumen de descarga de presentaciones de SlideShare")
        print("="*70)

        if "total_summary" in results:
            summary = results["total_summary"]
            print(f"📁 Archivos CSV procesados: {summary.get('total_csv_files', 0)}")
            print(f"📊 Total de presentaciones: {summary.get('total_presentations', 0)}")
            print(f"✅ Descargadas correctamente: {summary.get('successful_downloads', 0)}")
            print(f"❌ Descargas fallidas: {summary.get('failed_downloads', 0)}")
            print(f"🖼️  Total de diapositivas: {summary.get('total_slides', 0)}")

            if summary.get('total_presentations', 0) > 0:
                success_rate = (summary.get('successful_downloads', 0) /
                              summary.get('total_presentations', 1)) * 100
                print(f"📈 Tasa de éxito: {success_rate:.1f}%")

        elif "summary" in results:
            summary = results["summary"]
            print(f"📊 Total de presentaciones: {summary.get('total_presentations', 0)}")
            print(f"✅ Descargadas correctamente: {summary.get('successful_downloads', 0)}")
            print(f"❌ Descargas fallidas: {summary.get('failed_downloads', 0)}")
            print(f"🖼️  Total de diapositivas: {summary.get('total_slides', 0)}")

        if "output_directory" in results:
            print(f"📁 Directorio de salida: {results['output_directory']}")

        print("="*70)
