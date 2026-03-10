"""
clean_input.py — Utility untuk membersihkan dan validasi input CSV

Usage:
    python clean_input.py --input hospitals.csv --output hospitals_clean.csv
    python clean_input.py --input hospitals.csv --output hospitals_clean.csv --no-validate
"""

import argparse
import csv
import sys
import logging
from typing import List, Set

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
log = logging.getLogger(__name__)


def validate_rs_name(name: str, strict: bool = True) -> tuple[bool, str]:
    """
    Validate if a name is likely a hospital/RS name
    
    Returns: (is_valid, reason)
    """
    if not name or not name.strip():
        return False, "Empty"
    
    name_lower = name.lower().strip()
    
    # Check minimum length
    if len(name_lower) < 3:
        return False, "Too short"
    
    if not strict:
        return True, "OK (no-validate mode)"
    
    # Valid RS keywords
    valid_keywords = [
        'rs ', 'rumah sakit', 'hospital', 'klinik', 'puskesmas',
        'rsud', 'rsup', 'rsu', 'rsia', 'rskd', 'rsj', 'rsjd',
        'rs.', 'klinik', 'balai', 'puskesmas', 'pkm', 'medical center'
    ]
    
    has_keyword = any(keyword in name_lower for keyword in valid_keywords)
    
    if not has_keyword:
        return False, "No RS keyword found"
    
    # Blacklist patterns (things that are definitely NOT hospitals)
    blacklist_patterns = [
        'pt ', 'cv ', 'toko', 'warung', 'restoran', 'cafe',
        'hotel', 'pembantu', 'uang', 'bank', 'atm',
        'apotek', 'pharmacy', 'tamu', 'penginapan'
    ]
    
    has_blacklist = any(pattern in name_lower for pattern in blacklist_patterns)
    
    if has_blacklist:
        return False, "Contains blacklist pattern"
    
    return True, "Valid"


def clean_input_csv(
    input_csv: str,
    output_csv: str,
    column: str = "nama_rs",
    remove_duplicates: bool = True,
    validate: bool = True,
) -> tuple[int, int, int]:
    """
    Clean and validate input CSV
    
    Returns: (total, valid, removed)
    """
    log.info(f"📂 Reading: {input_csv}")
    
    valid_entries = []
    seen = set()
    stats = {
        "total": 0,
        "empty": 0,
        "duplicates": 0,
        "invalid": 0,
        "valid": 0
    }
    
    with open(input_csv, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        
        if column not in (reader.fieldnames or []):
            log.error(f"❌ Column '{column}' not found in CSV")
            log.error(f"   Available: {', '.join(reader.fieldnames or [])}")
            sys.exit(1)
        
        for i, row in enumerate(reader, start=2):
            stats["total"] += 1
            name = row.get(column, '').strip()
            
            # Check empty
            if not name:
                log.warning(f"⚠️  Row {i}: Empty, skipped")
                stats["empty"] += 1
                continue
            
            # Check duplicates
            if remove_duplicates:
                name_norm = name.lower()
                if name_norm in seen:
                    log.warning(f"⚠️  Row {i}: Duplicate '{name[:40]}', skipped")
                    stats["duplicates"] += 1
                    continue
                seen.add(name_norm)
            
            # Validate RS name
            if validate:
                is_valid, reason = validate_rs_name(name, strict=True)
                if not is_valid:
                    log.warning(f"⚠️  Row {i}: Invalid - {reason} | '{name[:40]}'")
                    stats["invalid"] += 1
                    continue
            
            # Valid entry
            valid_entries.append(row)
            stats["valid"] += 1
            log.debug(f"✅ Row {i}: '{name[:50]}'")
    
    # Write cleaned CSV
    if valid_entries:
        fieldnames = list(valid_entries[0].keys())
        with open(output_csv, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(valid_entries)
        
        log.info(f"✅ Cleaned CSV saved: {output_csv}")
    else:
        log.error(f"❌ No valid entries found!")
        sys.exit(1)
    
    # Summary
    log.info("\n" + "="*60)
    log.info("📊 CLEANING SUMMARY")
    log.info("="*60)
    log.info(f"Total rows       : {stats['total']}")
    log.info(f"Valid rows       : {stats['valid']} ({stats['valid']/stats['total']*100:.1f}%)")
    log.info(f"Empty rows       : {stats['empty']}")
    log.info(f"Duplicates       : {stats['duplicates']}")
    log.info(f"Invalid names    : {stats['invalid']}")
    log.info(f"Removed total    : {stats['empty'] + stats['duplicates'] + stats['invalid']}")
    log.info("="*60)
    
    return stats["total"], stats["valid"], stats["empty"] + stats["duplicates"] + stats["invalid"]


def main():
    parser = argparse.ArgumentParser(
        description="Clean and validate hospital CSV input"
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Input CSV file"
    )
    parser.add_argument(
        "--output", "-o",
        required=True,
        help="Output cleaned CSV file"
    )
    parser.add_argument(
        "--column", "-c",
        default="nama_rs",
        help="Column name containing hospital names (default: nama_rs)"
    )
    parser.add_argument(
        "--no-duplicates",
        action="store_true",
        help="Keep duplicate entries"
    )
    parser.add_argument(
        "--no-validate",
        action="store_true",
        help="Skip RS name validation (keep all non-empty)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show all entries being processed"
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        log.setLevel(logging.DEBUG)
    
    total, valid, removed = clean_input_csv(
        input_csv=args.input,
        output_csv=args.output,
        column=args.column,
        remove_duplicates=not args.no_duplicates,
        validate=not args.no_validate
    )
    
    if removed > 0:
        log.info(f"\n💡 Tip: Use '{args.output}' as input for scraping")


if __name__ == "__main__":
    main()