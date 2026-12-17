#!/usr/bin/env python3
"""
Clase principal del extractor de SlideShare

Contiene la clase SlideShareScraper y la lógica de extracción relacionada.
"""

import csv
import time
import re
import os
import logging
from typing import List, Dict, Optional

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
from .constants import SECTION_PATTERNS


class SlideShareScraper:
    """Clase extractora de SlideShare"""

    def __init__(self, download_num: int = None, headless: bool = None,
                 section_type: str = "featured", config: dict = None,
                 environment: str = "development"):
        """
        Inicializa el extractor

        Args:
            download_num: cantidad a extraer; por defecto se lee del archivo de configuración
            headless: si se usa modo sin interfaz; por defecto se lee del archivo de configuración
            section_type: tipo de sección a extraer (featured, popular, new)
            config: diccionario de configuración personalizado
            environment: entorno (development, production, testing)
        """
        # Cargar la configuración
        self.config = config or get_environment_config(environment)

        # Establecer parámetros
        self.download_num = download_num or self.config["download"]["default_num"]
        self.headless = headless if headless is not None else self.config["download"]["default_headless"]
        self.delay = self.config["download"]["default_delay"]
        self.section_type = section_type

        # Relacionado con WebDriver
        self.driver = None
        self.wait = None

        # Estadísticas
        self.stats = {
            "total_scraped": 0,
            "errors": 0,
            "start_time": None,
            "end_time": None,
        }

        # Configurar el log
        self._setup_logging()

    def _setup_logging(self):
        """Configura el sistema de log"""
        log_config = self.config["logging"]

        # Configurar el formato del log
        logging.basicConfig(
            level=getattr(logging, log_config["level"]),
            format=log_config["format"],
            handlers=[
                logging.FileHandler(log_config["file"], encoding='utf-8'),
                logging.StreamHandler()
            ]
        )

        self.logger = logging.getLogger(__name__)

    def setup_driver(self):
        """Configura el WebDriver"""
        try:
            chrome_options = Options()

            # Opciones básicas
            if self.headless:
                chrome_options.add_argument("--headless")

            # Cargar las opciones de Chrome desde el archivo de configuración
            for option in self.config["chrome_options"]:
                chrome_options.add_argument(option)

            # Establecer tamaño de ventana y User-Agent
            chrome_options.add_argument(f"--window-size={self.config['browser']['window_size']}")
            chrome_options.add_argument(f"--user-agent={self.config['browser']['user_agent']}")

            # Mantener la ventana del navegador abierta si el script termina inesperadamente
            chrome_options.add_experimental_option("detach", True)

            # Crear el WebDriver
            try:
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
            except WebDriverException as e:
                if "cannot find Chrome binary" in str(e):
                    self.logger.error("No se encontró el navegador Chrome; verifique que esté instalado")
                    self.logger.info("Intentando con el navegador Edge...")
                    # Intentar con Edge como alternativa
                    edge_options = EdgeOptions()
                    if self.headless:
                        edge_options.add_argument("--headless")
                    for option in self.config["chrome_options"]:
                        edge_options.add_argument(option)

                    edge_service = EdgeService(EdgeChromiumDriverManager().install())
                    self.driver = webdriver.Edge(service=edge_service, options=edge_options)
                else:
                    raise e

            # Establecer los tiempos máximos de espera
            self.driver.set_page_load_timeout(self.config["browser"]["page_load_timeout"])
            self.wait = WebDriverWait(self.driver, self.config["browser"]["timeout"])

            self.logger.info("WebDriver configurado")

        except Exception as e:
            self.logger.error("Error al configurar WebDriver: %s", e)
            raise

    def extract_category_from_title(self, title_text: str, pattern: str = "Featured in") -> Optional[str]:
        """
        Extrae el nombre de la categoría a partir del título

        Args:
            title_text: texto del título, p. ej. "Featured in Business" o "Most popular in Technology"
            pattern: patrón a buscar, p. ej. "Featured in" o "Most popular in"

        Returns:
            nombre de la categoría, p. ej. "Business"
        """
        # Escapar caracteres especiales y construir la expresión regular
        escaped_pattern = re.escape(pattern)
        match = re.search(f'{escaped_pattern} (.+)', title_text)
        return match.group(1) if match else None

    def find_target_section(self) -> Optional[tuple]:
        """
        Busca la sección correspondiente según section_type

        Returns:
            (section_element, category_name) o None
        """
        try:
            pattern = SECTION_PATTERNS.get(self.section_type, "Featured in")
            self.logger.info("Buscando la sección %s...", pattern)

            # Usar el selector del archivo de configuración
            sections = self.driver.find_elements(By.CSS_SELECTOR, self.config["selectors"]["section"])
            self.logger.info("Se encontraron %d elementos section", len(sections))

            for i, section in enumerate(sections, 1):
                try:
                    h2_element = section.find_element(By.CSS_SELECTOR, self.config["selectors"]["section_title"])
                    title_text = h2_element.text.strip()

                    self.logger.debug("Revisando el título de la section %d: %s", i, title_text)

                    if pattern in title_text:
                        category = self.extract_category_from_title(title_text, pattern)
                        if category:
                            self.logger.info("Se encontró la sección %s: %s", pattern, title_text)
                            return section, category

                except NoSuchElementException:
                    self.logger.debug("La section %d no tiene título h2", i)
                    continue

        except Exception as e:
            self.logger.error("Error al buscar la sección %s: %s", pattern, e)
            self.stats["errors"] += 1

        self.logger.warning("No se encontró la sección %s", pattern)
        return None

    def extract_slideshow_data(self, section) -> List[Dict[str, str]]:
        """
        Extrae los datos de las presentaciones de una sección

        Args:
            section: elemento de la sección

        Returns:
            lista de datos de presentaciones
        """
        slideshow_data = []

        try:
            # Usar los selectores del archivo de configuración
            selectors = self.config["selectors"]
            cards = section.find_elements(By.CSS_SELECTOR, selectors["slideshow_card"])

            self.logger.info("Se encontraron %d tarjetas de presentación", len(cards))

            for i, card in enumerate(cards, 1):
                try:
                    # Extraer el enlace
                    link_element = card.find_element(By.CSS_SELECTOR, selectors["slideshow_link"])
                    link = link_element.get_attribute("href")

                    # Extraer el título
                    title_element = card.find_element(By.CSS_SELECTOR, selectors["slideshow_title"])
                    title = title_element.text.strip()

                    # Validar los datos
                    if self._validate_data(title, link):
                        slideshow_data.append({
                            "Número": str(len(slideshow_data) + 1),
                            "Título": title,
                            "Enlace": link
                        })
                        self.logger.debug("Extraído el elemento %d: %s...", len(slideshow_data), title[:50])

                except NoSuchElementException as e:
                    self.logger.warning("Error al extraer la tarjeta %d: %s", i, e)
                    self.stats["errors"] += 1
                    continue

        except Exception as e:
            self.logger.error("Error al extraer los datos de presentaciones: %s", e)
            self.stats["errors"] += 1

        self.logger.info("Se extrajeron correctamente %d presentaciones", len(slideshow_data))
        return slideshow_data

    def _validate_data(self, title: str, link: str) -> bool:
        """
        Verifica que los datos sean válidos

        Args:
            title: título de la presentación
            link: enlace de la presentación

        Returns:
            si son válidos
        """
        validation = self.config["validation"]

        # Comprobar la longitud del título
        if not (validation["min_title_length"] <= len(title) <= validation["max_title_length"]):
            self.logger.warning("La longitud del título no cumple los requisitos: %s", title)
            return False

        # Comprobar el formato de la URL
        if not link or not any(part in link for part in validation["required_url_parts"]):
            self.logger.warning("Formato de URL incorrecto: %s", link)
            return False

        return True

    def click_show_more_button(self, section) -> bool:
        """
        Pulsa el botón "Show More"

        Args:
            section: elemento de la sección

        Returns:
            si se pudo pulsar
        """
        try:
            # Usar el selector del archivo de configuración
            show_more_button = section.find_element(
                By.CSS_SELECTOR,
                self.config["selectors"]["show_more_button"]
            )

            if show_more_button.is_displayed() and show_more_button.is_enabled():
                self.logger.info("Pulsando el botón Show More...")
                self.driver.execute_script("arguments[0].click();", show_more_button)

                # Usar el tiempo de espera del archivo de configuración
                time.sleep(self.delay)
                return True
            else:
                self.logger.info("El botón Show More no está disponible")
                return False

        except NoSuchElementException:
            self.logger.info("No se encontró el botón Show More")
            return False
        except Exception as e:
            self.logger.error("Error al pulsar el botón Show More: %s", e)
            self.stats["errors"] += 1
            return False

    def save_to_csv(self, data: List[Dict[str, str]], filename: str):
        """
        Guarda los datos en un archivo CSV

        Args:
            data: datos a guardar
            filename: nombre del archivo
        """
        try:
            # Asegurar que el directorio de salida existe
            output_dir = self.config["files"]["output_directory"]
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)

            # Ruta completa del archivo
            filepath = os.path.join(output_dir, filename)

            # Usar la configuración del archivo de configuración
            file_config = self.config["files"]

            with open(filepath, 'w', newline='', encoding=file_config["csv_encoding"]) as csvfile:
                if data:
                    fieldnames = self.config["output"]["csv"]["fields"]
                    writer = csv.DictWriter(
                        csvfile,
                        fieldnames=fieldnames,
                        delimiter=file_config["csv_delimiter"]
                    )

                    writer.writeheader()
                    writer.writerows(data)

                    self.logger.info("Se guardaron %d elementos en %s", len(data), filepath)
                else:
                    self.logger.warning("No hay datos para guardar")

        except Exception as e:
            self.logger.error("Error al guardar el archivo CSV: %s", e)
            self.stats["errors"] += 1

    def _is_duplicate(self, item: Dict[str, str], existing_data: List[Dict[str, str]]) -> bool:
        """
        Comprueba si un elemento está duplicado

        Args:
            item: elemento a comprobar
            existing_data: lista de datos existentes

        Returns:
            si está duplicado
        """
        if not self.config["cleaning"]["remove_duplicates"]:
            return False

        for existing_item in existing_data:
            if (item.get("Título") == existing_item.get("Título") and
                item.get("Enlace") == existing_item.get("Enlace")):
                return True
        return False

    def _finalize_data(self, data: List[Dict[str, str]]):
        """
        Procesamiento final de los datos

        Args:
            data: lista de datos a procesar
        """
        cleaning_config = self.config["cleaning"]

        for i, item in enumerate(data, 1):
            # Renumerar
            item["Número"] = str(i)

            # Limpiar espacios en blanco
            if cleaning_config["trim_whitespace"]:
                for key, value in item.items():
                    if isinstance(value, str):
                        item[key] = value.strip()

            # Normalizar la URL
            if cleaning_config["normalize_urls"] and "Enlace" in item:
                url = item["Enlace"]
                if url and not url.startswith(("http://", "https://")):
                    item["Enlace"] = "https://" + url

    def _print_summary(self):
        """Muestra el resumen de la extracción"""
        duration = self.stats["end_time"] - self.stats["start_time"]

        self.logger.info("=" * 50)
        self.logger.info("Resumen de la extracción")
        self.logger.info("=" * 50)
        self.logger.info("Total extraído: %d elementos", self.stats['total_scraped'])
        self.logger.info("Errores: %d", self.stats['errors'])
        self.logger.info("Tiempo de ejecución: %.2f segundos", duration)
        self.logger.info("Velocidad media: %.2f elementos/segundo", self.stats['total_scraped']/duration)
        self.logger.info("=" * 50)

    def scrape_slideshare(self, url: str):
        """
        Función principal de extracción

        Args:
            url: URL de la página de SlideShare
        """
        self.stats["start_time"] = time.time()

        try:
            self.logger.info("Iniciando extracción: %s", url)
            self.setup_driver()

            # Cargar la página
            self.driver.get(url)
            time.sleep(5)

            # Buscar la sección objetivo
            result = self.find_target_section()
            if not result:
                section_patterns = {
                    "featured": "Featured",
                    "popular": "Most popular",
                    "new": "New"
                }
                pattern_name = section_patterns.get(self.section_type, "Featured")
                self.logger.warning("No se encontró la sección %s", pattern_name)
                return

            section, category = result
            all_data = []
            consecutive_errors = 0
            max_errors = self.config["error"]["max_consecutive_errors"]

            self.logger.info("Iniciando extracción de presentaciones de la categoría %s...", category)

            # Seguir extrayendo hasta alcanzar la cantidad indicada
            while len(all_data) < self.download_num:
                try:
                    # Extraer los datos de la página actual
                    current_data = self.extract_slideshow_data(section)

                    # Filtrar duplicados
                    new_items = 0
                    for item in current_data:
                        if self._is_duplicate(item, all_data):
                            continue
                        if len(all_data) < self.download_num:
                            all_data.append(item)
                            new_items += 1

                    self.logger.info("Llevamos %d elementos extraídos (%d nuevos)", len(all_data), new_items)

                    # Si se alcanzó la cantidad objetivo, detener
                    if len(all_data) >= self.download_num:
                        break

                    # Si no hay datos nuevos y no se puede pulsar Show More, detener
                    if new_items == 0:
                        if not self.click_show_more_button(section):
                            self.logger.info("No se puede cargar más contenido; deteniendo la extracción")
                            break
                    else:
                        # Si hubo datos nuevos, también intentar cargar más
                        self.click_show_more_button(section)

                    consecutive_errors = 0  # Reiniciar el contador de errores

                except Exception as e:
                    consecutive_errors += 1
                    self.logger.error("Error durante la extracción (%d/%d): %s", consecutive_errors, max_errors, e)

                    if consecutive_errors >= max_errors:
                        self.logger.error("Demasiados errores consecutivos; deteniendo la extracción")
                        break

                    time.sleep(2)  # Pausa breve tras un error

            # Renumerar y limpiar los datos
            self._finalize_data(all_data)

            # Guardar en CSV; el nombre del archivo incluye el tipo de sección
            section_name = self.section_type.capitalize()
            filename = f"{category}_{section_name}.csv"
            self.save_to_csv(all_data, filename)

            self.stats["total_scraped"] = len(all_data)
            self.stats["end_time"] = time.time()

            self._print_summary()

        except Exception as e:
            self.logger.error("Error durante la extracción: %s", e)
            self.stats["errors"] += 1
        finally:
            if self.driver:
                self.driver.quit()
                self.logger.info("WebDriver cerrado")
