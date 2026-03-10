"""

🚀 QUICK START:
    python main.py --input daftar_rs.csv

📊 WITH WORKERS & DELAY:
    python main.py --input daftar_rs.csv --workers 5

🌐 WITH PROXIES:
    python main.py --input daftar_rs.csv --proxies proxies.txt --workers 4

📍 SKIP COORDINATES (2x faster):
    python main.py --input daftar_rs.csv --no-coords --workers 5

🔁 RESUME INTERRUPTED SCRAPING:
    python main.py --input daftar_rs.csv --resume

🕐 CUSTOM DELAY:
    python main.py --input daftar_rs.csv --workers 3 --delay-min 1.0 --delay-max 2.5

"""

import argparse
import csv
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import List, Set, Optional

from Scraper import scrape_all, performance_report

# Setup logging with colors (if available)
try:
    import colorlog
    handler = colorlog.StreamHandler()
    handler.setFormatter(colorlog.ColoredFormatter(
        "%(log_color)s%(asctime)s [%(levelname)s]%(reset)s %(message)s",
        datefmt="%H:%M:%S",
        log_colors={
            'DEBUG': 'cyan',
            'INFO': 'green',
            'WARNING': 'yellow',
            'ERROR': 'red',
            'CRITICAL': 'red,bg_white',
        }
    ))
    log = colorlog.getLogger(__name__)
    log.addHandler(handler)
    log.setLevel(logging.INFO)
except ImportError:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S"
    )
    log = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# DEFAULT CONFIGURATION
# ─────────────────────────────────────────────

DEFAULT_DELAY_MIN    = 0.5
DEFAULT_DELAY_MAX    = 1.2
DEFAULT_WORKERS      = 3
DEFAULT_RESTART_EVERY = 15


# ─────────────────────────────────────────────
# INPUT VALIDATION & READING
# ─────────────────────────────────────────────

def validate_file_exists(filepath: str, file_type: str = "File") -> None:
    """Validate file exists or exit with error"""
    if not os.path.exists(filepath):
        log.error(f"❌ {file_type} tidak ditemukan: {filepath}")
        sys.exit(1)


def read_queries(filepath: str, column: str = "nama_rs") -> List[str]:
    """Read hospital queries from CSV file"""
    validate_file_exists(filepath, "File CSV input")
    
    queries = []
    try:
        with open(filepath, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            
            if not reader.fieldnames:
                log.error(f"❌ File CSV kosong atau tidak valid: {filepath}")
                sys.exit(1)

            if column not in reader.fieldnames:
                available = ", ".join(reader.fieldnames)
                log.error(
                    f"❌ Kolom '{column}' tidak ditemukan.\n"
                    f"   Kolom tersedia: {available}\n"
                    f"   Gunakan --column <nama_kolom>"
                )
                sys.exit(1)

            for i, row in enumerate(reader, start=2):
                val = row.get(column, "").strip()
                if val:
                    queries.append(val)
                elif val == "":
                    log.warning(f"⚠️  Baris {i}: kolom '{column}' kosong, dilewati")

        if not queries:
            log.error(f"❌ Tidak ada data yang valid di kolom '{column}'")
            sys.exit(1)

        log.info(f"📂 Loaded {len(queries)} RS dari '{filepath}' (kolom: '{column}')")
        return queries
        
    except UnicodeDecodeError:
        log.error(f"❌ Encoding error. Pastikan file UTF-8. Coba convert dulu.")
        sys.exit(1)
    except Exception as e:
        log.error(f"❌ Error membaca CSV: {e}")
        sys.exit(1)


# ─────────────────────────────────────────────
# PROXY MANAGEMENT
# ─────────────────────────────────────────────

def read_proxies(filepath: str) -> List[str]:
    """Read and validate proxy list"""
    validate_file_exists(filepath, "File proxy")
    
    proxies = []
    invalid_count = 0
    
    with open(filepath, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, start=1):
            line = line.strip()
            
            # Skip comments and empty lines
            if not line or line.startswith("#"):
                continue
            
            # Basic proxy format validation
            if any(line.startswith(proto) for proto in ["http://", "https://", "socks5://", "socks4://"]):
                proxies.append(line)
            else:
                log.warning(f"⚠️  Baris {line_num}: format proxy tidak valid: {line[:50]}")
                invalid_count += 1
    
    if invalid_count > 0:
        log.warning(f"⚠️  {invalid_count} proxy diabaikan karena format tidak valid")
    
    if not proxies:
        log.error(f"❌ Tidak ada proxy yang valid di file: {filepath}")
        sys.exit(1)
    
    log.info(f"🌐 Loaded {len(proxies)} valid proxies")
    return proxies


# ─────────────────────────────────────────────
# RESUME FUNCTIONALITY
# ─────────────────────────────────────────────

def get_already_scraped(output_csv: str, column: str = "nama_rs") -> Set[str]:
    """Get set of already scraped hospitals for resume functionality"""
    if not os.path.exists(output_csv):
        return set()
    
    done = set()
    try:
        with open(output_csv, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                val = row.get(column, "").strip()
                if val:
                    done.add(val.lower())
        
        log.info(f"🔁 Resume: {len(done)} RS sudah terscrape, akan di-skip")
        return done
        
    except Exception as e:
        log.warning(f"⚠️  Error membaca file resume: {e}")
        return set()


# ─────────────────────────────────────────────
# PROGRESS TRACKING
# ─────────────────────────────────────────────

def estimate_time(total: int, workers: int, avg_time_per_rs: float = 3.5) -> str:
    """Estimate total scraping time"""
    total_seconds = (total / workers) * avg_time_per_rs
    
    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    
    if hours > 0:
        return f"~{hours}h {minutes}m"
    else:
        return f"~{minutes}m"


# ─────────────────────────────────────────────
# CONFIGURATION DISPLAY
# ─────────────────────────────────────────────

def display_config(args, queries: List[str], proxies: Optional[List[str]] = None):
    """Display scraping configuration before start"""
    log.info("=" * 60)
    log.info("🎯 KONFIGURASI SCRAPING")
    log.info("=" * 60)
    log.info(f"📊 Total RS       : {len(queries)}")
    log.info(f"⚙️  Workers        : {args.workers}")
    log.info(f"⏱️  Delay range    : {args.delay_min}-{args.delay_max}s")
    log.info(f"🔄 Restart every  : {args.restart_every}")
    log.info(f"📍 Fetch coords   : {'No' if args.no_coords else 'Yes'}")
    log.info(f"🔄 Retry          : {'Yes' if args.Retry else 'No'}")
    if args.Retry:
        log.info(f"   Min fields    : {args.min_fields}")
        log.info(f"   Retry CAPTCHA : {'Yes' if args.retry_captcha else 'No'}")
    log.info(f"👁️  Browser        : {'Visible' if args.visible else 'Headless'}")
    log.info(f"🌐 Proxies        : {len(proxies) if proxies else 0}")
    log.info(f"📝 Output         : {args.output}")

    avg_time = 2.5 if args.no_coords else 3.5
    eta = estimate_time(len(queries), args.workers, avg_time)
    log.info(f"⏰ Estimasi waktu : {eta}")
    log.info("=" * 60)


# ─────────────────────────────────────────────
# BACKUP FUNCTIONALITY
# ─────────────────────────────────────────────

def create_backup(output_csv: str) -> None:
    """Create timestamped backup of existing output"""
    if os.path.exists(output_csv):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"{output_csv}.backup_{timestamp}"
        
        try:
            import shutil
            shutil.copy2(output_csv, backup_path)
            log.info(f"💾 Backup created: {backup_path}")
        except Exception as e:
            log.warning(f"⚠️  Failed to create backup: {e}")


# ─────────────────────────────────────────────
# POST-SCRAPING REPORT
# ─────────────────────────────────────────────

def display_summary(results: list, elapsed_time: float, output_csv: str):
    """Display comprehensive scraping summary"""
    report = performance_report(results)
    
    log.info("\n" + "=" * 60)
    log.info("🎉 SCRAPING SELESAI!")
    log.info("=" * 60)
    log.info(f"⏱️  Total waktu    : {elapsed_time/60:.1f} menit ({elapsed_time:.0f}s)")
    log.info(f"📊 Total RS       : {report['total']}")
    log.info(f"✅ Berhasil       : {report['success']} ({report['success_rate']})")
    log.info(f"📍 Dengan coords  : {report['with_coordinates']} ({report['coord_rate']})")
    log.info(f"❌ Tidak ditemukan: {report['not_found']}")
    log.info(f"🔒 CAPTCHA gagal  : {report['captcha_failed']}")
    log.info(f"⚠️  Error lainnya : {report['errors']}")
    log.info(f"📝 Saved to       : {output_csv}")
    
    rate = report['total'] / elapsed_time if elapsed_time > 0 else 0
    log.info(f"⚡ Speed          : {rate:.2f} RS/detik ({rate*60:.1f} RS/menit)")
    
    log.info("=" * 60)


# ─────────────────────────────────────────────
# MAIN FUNCTION
# ─────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="🏥 Knowledge Panel Scraper untuk Rumah Sakit",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage (default: 3 workers, delay 0.5-1.2s)
  python main.py --input hospitals.csv

  # 5 workers, default delay
  python main.py --input hospitals.csv --workers 5

  # Custom workers + custom delay
  python main.py --input hospitals.csv --workers 5 --delay-min 1.0 --delay-max 2.5

  # With proxies
  python main.py --input hospitals.csv --workers 4 --proxies proxies.txt

  # Resume interrupted scraping
  python main.py --input hospitals.csv --resume

  # Skip coordinates untuk speed maksimal
  python main.py --input hospitals.csv --no-coords --workers 5
        """
    )
    
    # Input/Output
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path ke CSV input berisi daftar RS"
    )
    parser.add_argument(
        "--output", "-o",
        default="output.csv",
        help="Path ke CSV output (default: output.csv)"
    )
    parser.add_argument(
        "--column", "-c",
        default="nama_rs",
        help="Nama kolom di CSV berisi nama RS (default: nama_rs)"
    )
    
    # Proxy
    parser.add_argument(
        "--proxies", "-p",
        default=None,
        help="Path ke file .txt berisi daftar proxy"
    )
    
    # Workers & Delay — langsung tanpa preset
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Jumlah parallel workers 1-10 (default: {DEFAULT_WORKERS})"
    )
    parser.add_argument(
        "--delay-min",
        type=float,
        default=DEFAULT_DELAY_MIN,
        help=f"Delay minimum dalam detik (default: {DEFAULT_DELAY_MIN})"
    )
    parser.add_argument(
        "--delay-max",
        type=float,
        default=DEFAULT_DELAY_MAX,
        help=f"Delay maksimum dalam detik (default: {DEFAULT_DELAY_MAX})"
    )
    parser.add_argument(
        "--restart-every",
        type=int,
        default=DEFAULT_RESTART_EVERY,
        help=f"Restart browser tiap N query (default: {DEFAULT_RESTART_EVERY})"
    )
    
    # Features
    parser.add_argument(
        "--no-coords",
        action="store_true",
        help="Skip scraping koordinat (2x lebih cepat)"
    )
    parser.add_argument(
        "--visible",
        action="store_true",
        help="Tampilkan browser (untuk debugging)"
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume: skip RS yang sudah di output CSV"
    )
    parser.add_argument(
        "--backup",
        action="store_true",
        help="Buat backup output CSV sebelum mulai"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable debug logging"
    )
    parser.add_argument(
        "--Retry",
        action="store_true",
        help="Retry incomplete data after scraping finished"
    )
    parser.add_argument(
        "--retry-captcha",
        action="store_true",
        help="Retry CAPTCHA_FAILED entries in auto-retry (use with --Retry)"
    )
    parser.add_argument(
        "--min-fields",
        type=int,
        default=5,
        help="Minimum filled fields to consider complete (default: 5, use with --Retry)"
    )

    args = parser.parse_args()
    
    # Set log level
    if args.verbose:
        log.setLevel(logging.DEBUG)
        logging.getLogger("scraper").setLevel(logging.DEBUG)

    # Validate workers count
    if args.workers < 1 or args.workers > 10:
        log.warning(f"⚠️  Workers {args.workers} di luar range 1-10. Menggunakan {DEFAULT_WORKERS}.")
        args.workers = DEFAULT_WORKERS
    
    # Validate delay range
    if args.delay_min >= args.delay_max:
        log.error(f"❌ --delay-min ({args.delay_min}) harus lebih kecil dari --delay-max ({args.delay_max})")
        sys.exit(1)

    # Read input
    all_queries = read_queries(args.input, args.column)
    
    # Handle resume
    if args.resume:
        done = get_already_scraped(args.output, args.column)
        queries = [q for q in all_queries if q.lower() not in done]
        
        if not queries:
            log.info("✅ Semua RS sudah terscrape. Tidak ada yang perlu dikerjakan.")
            return
        
        log.info(f"📋 Sisa yang akan discrape: {len(queries)} RS")
    else:
        queries = all_queries
    
    # Read proxies
    proxies = read_proxies(args.proxies) if args.proxies else None
    
    # Create backup if requested
    if args.backup and not args.resume:
        create_backup(args.output)
    
    # Display configuration
    display_config(args, queries, proxies)
    
   
    # Start scraping
    log.info("\n🚀 MEMULAI SCRAPING...")
    start_time = time.time()
    
    try:
        results = scrape_all(
            queries=queries,
            output_csv=args.output,
            headless=not args.visible,
            delay_range=(args.delay_min, args.delay_max),
            restart_every=args.restart_every,
            workers=args.workers,
            proxies=proxies,
            fetch_coordinates=not args.no_coords,
        )
        
        elapsed = time.time() - start_time
        display_summary(results, elapsed, args.output)
        
        # RETRY if enabled
        if args.Retry:
            log.info("\n" + "="*70)
            log.info("🔄 SMART RETRY MODE ENABLED")
            log.info("="*70)
            
            from Scraper import analyze_and_retry_incomplete
            
            retry_stats = analyze_and_retry_incomplete(
                output_csv=args.output,
                input_queries=queries,
                headless=not args.visible,
                min_fields=args.min_fields,
                retry_captcha=args.retry_captcha,
                fetch_coordinates=not args.no_coords
            )
            
            if retry_stats['improved'] > 0:
                log.info("\n📊 UPDATED FINAL SUMMARY (after retry):")
                import csv as _csv
                updated_results = []
                with open(args.output, 'r', encoding='utf-8-sig') as f:
                    reader = _csv.DictReader(f)
                    for row in reader:
                        from Scraper import HospitalData
                        updated_results.append(HospitalData(**{k: v for k, v in row.items()}))
                
                display_summary(updated_results, elapsed, args.output)
        
    except KeyboardInterrupt:
        log.warning("\n⚠️  Scraping dihentikan oleh user (Ctrl+C)")
        log.info(f"💾 Data yang sudah terscrape tersimpan di: {args.output}")
        sys.exit(1)
    except Exception as e:
        log.error(f"\n❌ Fatal error: {e}")
        import traceback
        log.debug(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()