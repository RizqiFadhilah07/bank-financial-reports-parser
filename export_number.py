import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARSERS = HERE / "parsers"
sys.path.append(str(HERE))
sys.path.append(str(PARSERS))

from parsers import extractor
from db import get_connection
from parsers.main import load_lookup, add_term_variants, MIN_TEXT_CHARS
from parsers.numbering import number_lines
from parsers.numbering_map import compute_numbers, build_nomor_json
from parsers.pdf_reader import read_pages, clean_text

OUT = HERE / "baseline" / "nomor_metrik.json"

def resolve_pdf(file_path):
    p = Path(file_path)
    return p if p.is_absolute() else (PARSERS / p).resolve()

def cleaning(rest):
    return clean_text([rest]).strip()

def main():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT DB_NAME(), SUSER_SNAME()")
    db_name, user = cur.fetchone()
    print(f"DB_NAME={db_name} | SUSER_SNAME={user}")
    if db_name != "bank_data_pipeline_parser_test":
        raise SystemExit(f"DB salah: {db_name}")

    cur.execute(
        """
            SELECT metric_alias, category
            FROM master_metrics
        """
    )
    cat = {a: c for a, c in cur.fetchall()}

    cur.execute(
        """
            SELECT
                b.bank_id,
                b.bank_name,
                fr.period_date,
                fr.file_path
            FROM financial_reports fr
            JOIN banks b
            ON b.bank_id = fr.bank_id
            WHERE fr.file_path IS NOT NULL
            ORDER BY b.bank_name, fr.period_date
        """
    )
    jobs = cur.fetchall()

    lookups = {}
    hasil, dilewati = [], []
    for bank_id, bank_name, period_date, file_path in jobs:
        label = f"{bank_name} {period_date}"
        try:
            if bank_id not in lookups:
                lookups[bank_id] = add_term_variants(load_lookup(cur, bank_id), bank_name)
            lookup = lookups[bank_id]

            raw_pages = read_pages(resolve_pdf(file_path), bank_name)
            text = clean_text(raw_pages)
            if len(text.strip()) < MIN_TEXT_CHARS:
                dilewati.append((label, "PDF tanpa teks(gambar/scan)"))
                hasil.append((bank_name, period_date, None))
                continue

            lines = [ln for page in raw_pages for ln in page.split("\n")]
            numbered = number_lines(lines)
            numbers = compute_numbers(extractor, text, lookup, bank_name, cat, numbered, cleaning)
            if numbers is None:
                dilewati.append((label, "jumlah panggilan blank_out tidak cocok"))
            hasil.append((bank_name, period_date, numbers))
        except Exception as e:
            dilewati.append((label, f"{type(e).__name__}: {e}"))
            hasil.append((bank_name, period_date, None))

    conn.close()

    data = build_nomor_json(hasil)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Laporan diproses: {len(jobs)},dilewati/ditolak: {len(dilewati)}")
    for label, alasan in dilewati:
        print(f" - {label}: {alasan}")
    print("Tersimpan:", OUT)

if __name__ == "__main__":
    main()