import time
import csv
import os
import re
import random
import logging
import threading
from dataclasses import dataclass, fields, asdict
from typing import Tuple, List, Optional, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import lru_cache

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from RecaptchaSolver import RecaptchaSolver

_uc_patch_lock = threading.Lock()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
log = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# DATA MODEL
# ─────────────────────────────────────────────

@dataclass
class HospitalData:
    nama_rs: str = ""
    alamat: str = ""
    telepon: str = ""
    rating: str = ""
    jumlah_ulasan: str = ""
    jam_operasional: str = ""
    jumlah_kasur: str = ""
    provinsi: str = ""
    website: str = ""
    latitude: str = ""
    longitude: str = ""
    status: str = "OK"


# ─────────────────────────────────────────────
# DRIVER BUILDER
# ─────────────────────────────────────────────

def build_driver(headless: bool = True, proxy: str = None) -> uc.Chrome:
    """Optimized driver with performance tweaks"""
    options = uc.ChromeOptions()
    
    # Performance optimizations
    options.add_argument("--window-size=1280,900")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--lang=id-ID")
    
    # Speed optimizations
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-software-rasterizer")
    options.add_argument("--disable-background-networking")
    options.add_argument("--disable-background-timer-throttling")
    options.add_argument("--disable-backgrounding-occluded-windows")
    options.add_argument("--disable-renderer-backgrounding")
    options.add_argument("--disable-features=TranslateUI")
    options.add_argument("--disable-ipc-flooding-protection")
    
    # Reduce resource usage
    options.add_argument("--disable-images")
    options.add_experimental_option("prefs", {
        "profile.managed_default_content_settings.images": 2,
        "profile.default_content_setting_values.notifications": 2,
    })
    
    options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
    )

    if proxy:
        options.add_argument(f"--proxy-server={proxy}")
        log.info(f"🌐 Proxy: {proxy}")

    if headless:
        options.add_argument("--headless=new")
    
    options.page_load_strategy = 'eager'

    with _uc_patch_lock:
        driver = uc.Chrome(
            version_main=145,
            options=options,
            use_subprocess=True
        )

    driver.set_page_load_timeout(15)
    driver.set_script_timeout(10)
    
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3]});
            Object.defineProperty(navigator, 'languages', {get: () => ['id-ID', 'id']});
            window.chrome = { runtime: {} };
        """
    })

    return driver


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def _safe_text(driver, xpath: str, timeout: int = 1) -> str:
    try:
        el = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.XPATH, xpath))
        )
        return el.text.strip()
    except (TimeoutException, NoSuchElementException):
        return ""


def _safe_attr(driver, xpath: str, attr: str, timeout: int = 1) -> str:
    try:
        el = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.XPATH, xpath))
        )
        return (el.get_attribute(attr) or "").strip()
    except (TimeoutException, NoSuchElementException):
        return ""


@lru_cache(maxsize=100)
def _strip_prefix(text: str, *prefixes) -> str:
    for prefix in prefixes:
        if text.lower().startswith(prefix.lower()):
            text = text[len(prefix):].strip()
    return text.strip()


# ─────────────────────────────────────────────
# PARSE KNOWLEDGE PANEL
# ─────────────────────────────────────────────

def _bulk_extract(driver) -> dict:
    """Single JavaScript call to extract all data at once"""
    script = """
    function getText(attrid) {
        var el = document.querySelector("[data-attrid='" + attrid + "']");
        return el ? el.innerText.trim() : "";
    }
    function getHref(selector) {
        var el = document.querySelector(selector);
        return el ? el.href : "";
    }
    return {
        title:     getText("title"),
        subtitle:  getText("subtitle"),
        address:   getText("kc:/location/location:address"),
        phone:     getText("kc:/local:alt phone"),
        hours:     getText("kc:/location/location:hours"),
        beds:      getText("hw:/collection/locations:beds"),
        province:  getText("kc:/location/location:province"),
        website:   getHref("[data-attrid='kc:/local:unified_actions'] a[href*='http']"),
        maps_href: getHref("[data-attrid='kc:/local:unified_actions'] a[href*='maps']"),
    };
    """
    try:
        return driver.execute_script(script) or {}
    except Exception:
        return {}


def parse_knowledge_panel(driver, query: str) -> Tuple[HospitalData, str]:
    """Optimized parsing with compiled regex"""
    data = HospitalData()
    bulk = _bulk_extract(driver)

    # Nama RS
    data.nama_rs = bulk.get("title", "").strip() or query

    # Rating & Jumlah Ulasan
    subtitle = bulk.get("subtitle", "")
    if subtitle:
        lines = [l.strip() for l in subtitle.split("\n") if l.strip()]
        rating_pattern = re.compile(r'^(\d[,\.]\d)')
        review_pattern = re.compile(r'[0-9.]+')
        
        for line in lines:
            m = rating_pattern.match(line)
            if m:
                data.rating = m.group(1)
                rest = line[len(data.rating):].strip()
                if rest and any(k in rest.lower() for k in ["ulasan", "review"]):
                    data.jumlah_ulasan = rest
                break
        
        if not data.jumlah_ulasan:
            for line in lines:
                if any(k in line.lower() for k in ["ulasan", "review"]):
                    m = review_pattern.search(line.replace(',', ''))
                    data.jumlah_ulasan = m.group(0) if m else line
                    break

    # Field extraction
    data.alamat = _strip_prefix(bulk.get("address", ""), "Alamat:", "Address:")
    data.telepon = _strip_prefix(bulk.get("phone", ""), "Telepon:", "Phone:", "Tel:")
    
    # Jam Operasional
    hours_raw = bulk.get("hours", "")
    if hours_raw:
        hours_clean = _strip_prefix(hours_raw, "Hours:", "Jam:")
        data.jam_operasional = " | ".join(
            l.strip() for l in hours_clean.split("\n")
            if l.strip() and "jam lainnya" not in l.lower() and l.strip() != "·"
        )

    data.jumlah_kasur = _strip_prefix(bulk.get("beds", ""), "Jumlah kasur:", "Beds:")
    data.provinsi = _strip_prefix(bulk.get("province", ""), "Provinsi:", "Province:")
    data.website = bulk.get("website", "")

    return data, bulk.get("maps_href", "")


# ─────────────────────────────────────────────
# COORDINATE SCRAPER
# ─────────────────────────────────────────────

def scrape_koordinat(driver, maps_href: str = "") -> Tuple[str, str]:
    """Realistic coordinate extraction with smart waiting"""
    
    original_url = driver.current_url
    coord_pattern = re.compile(r'/@([-0-9.]+),([-0-9.]+)')
    
    # Quick check if coords already in URL
    if maps_href:
        early_match = coord_pattern.search(maps_href)
        if early_match:
            log.info(f"📍 Coords from URL: {early_match.group(1)}, {early_match.group(2)}")
            return (early_match.group(1), early_match.group(2))
    
    try:
        # Find maps link if not provided
        if not maps_href:
            js_find_maps = """
                var links = document.querySelectorAll('a[href*="maps"]');
                for (var i = 0; i < links.length; i++) {
                    if (links[i].href.includes('google.com/maps')) {
                        return links[i].href;
                    }
                }
                return null;
            """
            maps_href = driver.execute_script(js_find_maps)
            
            if not maps_href:
                log.warning("⚠️  Maps link not found")
                return ("", "")

        # Navigate to Maps
        log.info(f"🗺️  Opening Maps...")
        driver.get(maps_href)
        
        # Smart waiting with exponential backoff
        check_intervals = [0.2, 0.2, 0.3, 0.3, 0.5, 0.5, 0.7, 0.7, 1.0, 1.0]
        
        for i, interval in enumerate(check_intervals):
            current_url = driver.current_url
            match = coord_pattern.search(current_url)
            
            if match:
                lat, lng = match.group(1), match.group(2)
                log.info(f"📍 Coords found: {lat}, {lng}")
                driver.get(original_url)
                time.sleep(0.2)
                return (lat, lng)
            
            time.sleep(interval)
        
        # Fallback: page metadata
        try:
            js_extract_coords = """
                var meta = document.querySelector('meta[itemprop="geo"]');
                if (meta) {
                    var content = meta.getAttribute('content');
                    var match = content.match(/([-0-9.]+);\\s*([-0-9.]+)/);
                    if (match) return {lat: match[1], lng: match[2]};
                }
                
                var placeCard = document.querySelector('[data-lat][data-lng]');
                if (placeCard) {
                    return {
                        lat: placeCard.getAttribute('data-lat'),
                        lng: placeCard.getAttribute('data-lng')
                    };
                }
                return null;
            """
            coords_obj = driver.execute_script(js_extract_coords)
            if coords_obj and coords_obj.get('lat') and coords_obj.get('lng'):
                lat, lng = coords_obj['lat'], coords_obj['lng']
                log.info(f"📍 Coords from metadata: {lat}, {lng}")
                driver.get(original_url)
                time.sleep(0.2)
                return (lat, lng)
        except Exception:
            pass
        
        log.warning(f"⚠️  Coords not found")
        driver.get(original_url)
        time.sleep(0.2)
        return ("", "")

    except Exception as e:
        log.warning(f"⚠️  Coordinate error: {str(e)[:80]}")
        try:
            driver.get(original_url)
            time.sleep(0.2)
        except:
            pass
        return ("", "")


# ─────────────────────────────────────────────
# SINGLE RS SCRAPER (IMPROVED)
# ─────────────────────────────────────────────

def scrape_hospital(driver, query: str, max_captcha_retries: int = 2) -> Tuple[HospitalData, str]:
    """Improved scraping with better CAPTCHA & panel detection"""
    search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}&hl=id&gl=id"
    log.info(f"🔍 {query}")

    captcha_attempts = 0
    
    while captcha_attempts < max_captcha_retries:
        try:
            driver.get(search_url)
            time.sleep(random.uniform(0.8, 1.5))

            # Fast CAPTCHA check
            has_captcha = driver.execute_script("""
                return document.querySelector("iframe[title*='reCAPTCHA']") !== null;
            """)
            
            if has_captcha:
                log.warning(f"⚠️  CAPTCHA detected (attempt {captcha_attempts + 1}/{max_captcha_retries})")
                try:
                    solver = RecaptchaSolver(driver)
                    solve_success = solver.solveCaptcha()
                    
                    if solve_success:
                        log.info("✅ CAPTCHA solved")
                        time.sleep(2)
                        
                        # Refresh page after CAPTCHA
                        driver.get(search_url)
                        time.sleep(1.5)
                        
                        # Re-check if CAPTCHA still there
                        has_captcha_again = driver.execute_script("""
                            return document.querySelector("iframe[title*='reCAPTCHA']") !== null;
                        """)
                        
                        if has_captcha_again:
                            log.warning("⚠️  CAPTCHA still present, retry...")
                            captcha_attempts += 1
                            continue
                        else:
                            break
                    else:
                        log.error("❌ CAPTCHA solve failed")
                        captcha_attempts += 1
                        time.sleep(3)
                        continue
                        
                except Exception as ce:
                    log.error(f"❌ CAPTCHA error: {str(ce)[:100]}")
                    captcha_attempts += 1
                    if captcha_attempts >= max_captcha_retries:
                        return HospitalData(nama_rs=query, status="CAPTCHA_FAILED"), ""
                    time.sleep(3)
                    continue
            else:
                break

        except Exception as e:
            log.error(f"❌ Page load error: {str(e)[:100]}")
            captcha_attempts += 1
            continue
    
    if captcha_attempts >= max_captcha_retries:
        log.error(f"❌ Max CAPTCHA retries exceeded: {query}")
        return HospitalData(nama_rs=query, status="CAPTCHA_FAILED"), ""

    # Try to find knowledge panel
    try:
        time.sleep(1)
        
        # Multiple strategies
        panel_selectors = [
            "//*[@data-attrid='title']",
            "//div[@role='heading' and @aria-level='2']",
            "//div[contains(@class, 'knowledge-panel')]",
            "//*[@data-attrid='subtitle']",
        ]
        
        panel_found = False
        for selector in panel_selectors:
            try:
                WebDriverWait(driver, 2).until(
                    EC.presence_of_element_located((By.XPATH, selector))
                )
                panel_found = True
                break
            except TimeoutException:
                continue
        
        if not panel_found:
            has_panel = driver.execute_script("""
                return document.querySelector('[data-attrid="title"]') !== null ||
                       document.querySelector('[data-attrid="subtitle"]') !== null;
            """)
            
            if not has_panel:
                log.warning(f"⚠️  Panel not found: {query}")
                return HospitalData(nama_rs=query, status="NOT_FOUND"), ""

        # Parse
        t_start = time.time()
        data, maps_href = parse_knowledge_panel(driver, query)
        elapsed = time.time() - t_start
        
        log.info(f"✅ {data.nama_rs[:40]} | ⏱ {elapsed:.1f}s")
        return data, maps_href

    except Exception as e:
        log.error(f"❌ Parse error '{query}': {str(e)[:100]}")
        return HospitalData(nama_rs=query, status=f"ERROR"), ""


# ─────────────────────────────────────────────
# WORKER
# ─────────────────────────────────────────────

def _worker(
    queries: list,
    writer: csv.DictWriter,
    csv_lock: threading.Lock,
    counter: list,
    total: int,
    headless: bool,
    delay_range: tuple,
    restart_every: int,
    proxy: str = None,
    fetch_coordinates: bool = True,
) -> list:
    """Worker with adaptive delays and optional coordinate fetching"""
    results = []
    driver = build_driver(headless=headless, proxy=proxy)
    consecutive_errors = 0

    try:
        for i, query in enumerate(queries):
            # Smart driver restart
            if i > 0 and i % restart_every == 0:
                log.info("🔄 Restarting driver...")
                driver.quit()
                time.sleep(random.uniform(2, 3))
                driver = build_driver(headless=headless, proxy=proxy)
                consecutive_errors = 0

            data, maps_href = scrape_hospital(driver, query)
            results.append(data)

            # Track errors
            if "ERROR" in data.status or "FAILED" in data.status:
                consecutive_errors += 1
            else:
                consecutive_errors = 0

            # Get coordinates if successful
            if data.status == "OK" and fetch_coordinates:
                lat, lng = scrape_koordinat(driver, maps_href)
                data.latitude = lat
                data.longitude = lng
                if lat and lng:
                    log.info(f"📍 [{data.nama_rs[:30]}] {lat}, {lng}")
            elif data.status == "OK":
                log.info(f"⚡ Skipping coordinates: {data.nama_rs[:40]}")

            # Save to CSV - IMMEDIATE WRITE (flush to disk)
            with csv_lock:
                writer.writerow(asdict(data))
                csv_file.flush()  # Force write to disk
                os.fsync(csv_file.fileno())  # Ensure data written to physical disk
                counter[0] += 1
                status_icon = "✅" if data.status == "OK" else "⚠️"
                log.info(f"💾 [{counter[0]}/{total}] {status_icon} {data.nama_rs[:35]} | {data.status} | SAVED")

            # Adaptive delay
            if i < len(queries) - 1:
                if consecutive_errors > 2:
                    delay = random.uniform(delay_range[0] * 1.5, delay_range[1] * 1.5)
                    log.warning(f"⚠️  {consecutive_errors} errors, delay {delay:.1f}s")
                else:
                    delay = random.uniform(delay_range[0], delay_range[1])
                time.sleep(delay)

    except Exception as e:
        log.error(f"❌ Worker error: {e}")
    finally:
        try:
            driver.quit()
        except:
            pass

    return results


# ─────────────────────────────────────────────
# BATCH SCRAPER
# ─────────────────────────────────────────────

# Global csv_file for worker access
csv_file = None

def scrape_all(
    queries: list,
    output_csv: str = "output.csv",
    headless: bool = True,
    delay_range: tuple = (0.5, 1.5),
    restart_every: int = 20,
    workers: int = 3,
    proxies: list = None,
    fetch_coordinates: bool = True,
) -> list:
    """Parallel scraping with optional coordinate fetching"""
    
    global csv_file
    
    fieldnames = [f.name for f in fields(HospitalData)]
    write_header = not os.path.exists(output_csv)
    csv_file = open(output_csv, "a", newline="", encoding="utf-8-sig")
    writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
    if write_header:
        writer.writeheader()

    csv_lock = threading.Lock()
    counter = [0]
    total = len(queries)
    
    chunks = [queries[i::workers] for i in range(workers)]
    chunks = [c for c in chunks if c]

    if proxies:
        log.info(f"🌐 {len(proxies)} proxies for {len(chunks)} workers")
    
    coord_mode = "with coordinates" if fetch_coordinates else "NO coordinates (faster)"
    log.info(f"🚀 Starting {len(chunks)} workers | {coord_mode} | Delay {delay_range[0]}-{delay_range[1]}s")
    
    start_time = time.time()

    with ThreadPoolExecutor(max_workers=len(chunks), thread_name_prefix="Worker") as executor:
        futures = {}
        
        for idx, chunk in enumerate(chunks):
            proxy = proxies[idx % len(proxies)] if proxies else None
            
            future = executor.submit(
                _worker,
                chunk, writer, csv_lock,
                counter, total, headless, delay_range, restart_every,
                proxy=proxy,
                fetch_coordinates=fetch_coordinates
            )
            futures[future] = idx
            time.sleep(0.3)
        
        all_results = []
        for future in as_completed(futures):
            idx = futures[future]
            try:
                results = future.result()
                all_results.extend(results)
                log.info(f"✅ Worker-{idx+1} completed with {len(results)} results")
            except Exception as e:
                log.error(f"❌ Worker-{idx+1} failed: {e}")

    csv_file.close()
    
    elapsed = time.time() - start_time
    rate = counter[0] / elapsed if elapsed > 0 else 0
    
    log.info(f"\n🎉 DONE!")
    log.info(f"📊 {counter[0]} RS scraped in {elapsed:.1f}s ({rate:.2f} RS/s)")
    log.info(f"💾 Saved to: {output_csv}")
    
    return all_results


# ─────────────────────────────────────────────
# AUTO QUALITY CHECK & RETRY (BUILT-IN)
# ─────────────────────────────────────────────

def count_filled_fields(row: Dict[str, str]) -> int:
    """Count non-empty fields (exclude nama_rs and status)"""
    exclude = {'nama_rs', 'status'}
    return sum(1 for k, v in row.items() if k not in exclude and v and v.strip())


def analyze_and_retry_incomplete(
    output_csv: str,
    input_queries: List[str],
    headless: bool = True,
    min_fields: int = 5,
    retry_captcha: bool = False,
    fetch_coordinates: bool = True
) -> Dict:
    """
    SMART RETRY: Match input vs output, retry based on conditions
    
    Updates the SAME file (output_csv) with improved data
    """
    log.info("\n" + "="*70)
    log.info("🔍 SMART RETRY - Matching input vs output...")
    log.info("="*70)
    
    # Read output
    output_map = {}  # nama_rs -> row
    all_output_data = []
    
    with open(output_csv, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        
        for row in reader:
            all_output_data.append(row)
            output_map[row['nama_rs'].lower().strip()] = {
                'row': row,
                'index': len(all_output_data) - 1
            }
    
    # Categorize
    missing_from_output = []
    incomplete_data = []
    missing_coords = []
    error_status = []
    captcha_failed = []
    not_found = []
    complete = []
    
    log.info(f"Total input queries: {len(input_queries)}")
    log.info(f"Total output entries: {len(all_output_data)}")
    
    # Match input vs output
    for query in input_queries:
        query_norm = query.lower().strip()
        
        if query_norm in output_map:
            entry = output_map[query_norm]
            row = entry['row']
            status = row.get('status', '').strip()
            filled = count_filled_fields(row)
            has_coords = row.get('latitude') and row.get('longitude')
            
            if status == 'NOT_FOUND':
                not_found.append(query)
            elif status == 'CAPTCHA_FAILED':
                captcha_failed.append({
                    'query': query,
                    'entry': entry,
                    'reason': 'CAPTCHA_FAILED',
                    'filled': filled
                })
            elif 'ERROR' in status:
                error_status.append({
                    'query': query,
                    'entry': entry,
                    'reason': f'Status: {status}',
                    'filled': filled
                })
            elif status == 'OK':
                if not has_coords:
                    missing_coords.append({
                        'query': query,
                        'entry': entry,
                        'reason': 'Missing coordinates',
                        'filled': filled
                    })
                elif filled < min_fields:
                    incomplete_data.append({
                        'query': query,
                        'entry': entry,
                        'reason': f'Only {filled}/{min_fields} fields filled',
                        'filled': filled
                    })
                else:
                    complete.append(query)
            else:
                error_status.append({
                    'query': query,
                    'entry': entry,
                    'reason': f'Unknown status: {status}',
                    'filled': filled
                })
        else:
            missing_from_output.append(query)
    
    # Build retry list
    retry_list = []
    
    for query in missing_from_output:
        retry_list.append({
            'query': query,
            'entry': None,
            'reason': 'Missing from output',
            'category': 'MISSING'
        })
    
    for item in incomplete_data:
        retry_list.append({
            'query': item['query'],
            'entry': item['entry'],
            'reason': item['reason'],
            'category': 'INCOMPLETE'
        })
    
    for item in missing_coords:
        retry_list.append({
            'query': item['query'],
            'entry': item['entry'],
            'reason': item['reason'],
            'category': 'NO_COORDS'
        })
    
    for item in error_status:
        retry_list.append({
            'query': item['query'],
            'entry': item['entry'],
            'reason': item['reason'],
            'category': 'ERROR'
        })
    
    if retry_captcha:
        for item in captcha_failed:
            retry_list.append({
                'query': item['query'],
                'entry': item['entry'],
                'reason': item['reason'],
                'category': 'CAPTCHA'
            })
    
    # Display analysis
    log.info("\n📊 ANALYSIS RESULT:")
    log.info("-"*70)
    log.info(f"✅ Complete & OK       : {len(complete)}")
    log.info(f"❌ NOT_FOUND (skip)    : {len(not_found)}")
    log.info(f"")
    log.info(f"🔄 NEED RETRY:")
    log.info(f"   📝 Missing from output : {len(missing_from_output)}")
    log.info(f"   ⚠️  Incomplete data    : {len(incomplete_data)}")
    log.info(f"   📍 Missing coordinates: {len(missing_coords)}")
    log.info(f"   ❌ Error status       : {len(error_status)}")
    if retry_captcha:
        log.info(f"   🔒 CAPTCHA failed     : {len(captcha_failed)}")
    else:
        log.info(f"   🔒 CAPTCHA failed     : {len(captcha_failed)} (use --retry-captcha to retry)")
    log.info(f"")
    log.info(f"Total to retry: {len(retry_list)}")
    log.info("="*70)
    
    if not retry_list:
        log.info("✅ All data is complete! No retry needed.")
        return {'improved': 0, 'failed': 0, 'skipped': 0, 'new': 0}
    
    # Show samples
    log.info("\n🔄 RETRY CANDIDATES (samples):")
    log.info("-"*70)
    
    categories = {}
    for item in retry_list:
        cat = item['category']
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(item)
    
    for cat, items in categories.items():
        log.info(f"\n[{cat}] {len(items)} entries:")
        for i, item in enumerate(items[:3], 1):
            log.info(f"  {i}. {item['query'][:50]} - {item['reason']}")
        if len(items) > 3:
            log.info(f"     ... and {len(items) - 3} more")
    
    log.info("="*70)
    
    # Confirm
    try:
        confirm = input(f"\n🔄 Retry {len(retry_list)} entries? (y/n): ").lower().strip()
        if confirm != 'y':
            log.info("❌ Auto-retry cancelled by user")
            return {'improved': 0, 'failed': 0, 'skipped': len(retry_list), 'new': 0}
    except KeyboardInterrupt:
        log.info("\n❌ Auto-retry cancelled")
        return {'improved': 0, 'failed': 0, 'skipped': len(retry_list), 'new': 0}
    
    # Start retry
    log.info("\n🔄 Starting smart retry...")
    log.info("="*70)
    
    driver = build_driver(headless=headless)
    improved = 0
    failed = 0
    new_entries = 0
    
    try:
        for i, item in enumerate(retry_list, 1):
            query = item['query']
            entry = item['entry']
            category = item['category']
            
            log.info(f"\n[{i}/{len(retry_list)}] [{category}] {query[:50]}")
            log.info(f"   Reason: {item['reason']}")
            
            # Scrape
            new_data, maps_href = scrape_hospital(driver, query)
            
            # Get coordinates if needed
            if new_data.status == "OK" and fetch_coordinates:
                if not new_data.latitude or not new_data.longitude:
                    lat, lng = scrape_koordinat(driver, maps_href)
                    new_data.latitude = lat
                    new_data.longitude = lng
            
            # Decide action
            if category == 'MISSING':
                if new_data.status == "OK":
                    log.info(f"   ✅ NEW ENTRY ADDED")
                    all_output_data.append(asdict(new_data))
                    new_entries += 1
                elif new_data.status == "NOT_FOUND":
                    log.warning(f"   ❌ NOT_FOUND (adding anyway)")
                    all_output_data.append(asdict(new_data))
                    new_entries += 1
                else:
                    log.warning(f"   ❌ Failed: {new_data.status}")
                    all_output_data.append(asdict(new_data))
                    new_entries += 1
                    failed += 1
            else:
                old_row = entry['row']
                old_filled = count_filled_fields(old_row)
                new_filled = count_filled_fields(asdict(new_data))
                
                use_new = False
                
                if new_data.status == "OK" and new_filled > old_filled:
                    log.info(f"   ✅ IMPROVED: {old_filled} → {new_filled} fields")
                    use_new = True
                    improved += 1
                elif new_data.status == "OK" and new_filled >= old_filled:
                    log.info(f"   ✅ UPDATED: {new_filled} fields")
                    use_new = True
                elif new_data.status == "NOT_FOUND" and old_row['status'] != "NOT_FOUND":
                    log.warning(f"   ⚠️  Now NOT_FOUND (keeping old)")
                    use_new = False
                elif new_data.status in ["ERROR", "CAPTCHA_FAILED"]:
                    log.warning(f"   ❌ Retry failed: {new_data.status} (keeping old)")
                    use_new = False
                    failed += 1
                else:
                    log.info(f"   🔄 Using new: {new_data.status}")
                    use_new = True
                
                if use_new:
                    all_output_data[entry['index']] = asdict(new_data)
            
            if i < len(retry_list):
                time.sleep(1.5)
    
    finally:
        driver.quit()
    
    # Write updated data
    log.info("\n💾 Updating output file...")
    with open(output_csv, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_output_data)
        f.flush()
        os.fsync(f.fileno())
    
    log.info("✅ Output file updated!")
    
    # Summary
    log.info("\n" + "="*70)
    log.info("🔄 SMART RETRY SUMMARY")
    log.info("="*70)
    log.info(f"Total retried   : {len(retry_list)}")
    log.info(f"✅ Improved      : {improved}")
    log.info(f"➕ New entries  : {new_entries}")
    log.info(f"❌ Failed        : {failed}")
    log.info(f"⚖️  Other        : {len(retry_list) - improved - failed - new_entries}")
    log.info(f"")
    log.info(f"Final output    : {len(all_output_data)} entries")
    log.info("="*70)
    
    return {
        'improved': improved,
        'failed': failed,
        'skipped': 0,
        'new': new_entries
    }


# ─────────────────────────────────────────────
# PERFORMANCE REPORT
# ─────────────────────────────────────────────

def performance_report(results: List[HospitalData]) -> Dict:
    """Generate performance statistics"""
    total = len(results)
    ok = sum(1 for r in results if r.status == "OK")
    not_found = sum(1 for r in results if r.status == "NOT_FOUND")
    captcha_failed = sum(1 for r in results if r.status == "CAPTCHA_FAILED")
    errors = sum(1 for r in results if "ERROR" in r.status)
    
    with_coords = sum(1 for r in results if r.latitude and r.longitude)
    
    return {
        "total": total,
        "success": ok,
        "success_rate": f"{ok/total*100:.1f}%" if total > 0 else "0%",
        "not_found": not_found,
        "captcha_failed": captcha_failed,
        "errors": errors,
        "with_coordinates": with_coords,
        "coord_rate": f"{with_coords/ok*100:.1f}%" if ok > 0 else "0%"
    }