import argparse
import logging
import sys
import re
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE))
from db import get_connection

LOG_DIR = HERE / "logs"
logger = logging.getLogger("validate")

eligible_metric = {
    ("UOB", "minority_interest"): date(2026, 7, 31),
    ("UOB", "profit_loss_transfer_to_head_office"): date(2026, 7, 31),
    ("UOB", "total_equity_attributable_to_owners"): date(2026, 7, 31),
    ("Bank Mega Syariah", "minority_interest"): date(2026, 10, 31),
    ("Bank Mega Syariah", "total_equity_attributable_to_owners"): date(202, 10, 31),
}

LAPORAN_TIDAK_TERBACA = {
    ("Bank Mega Syariah", date(2026, 1, 31)): "PDF hasil scan, 0 karakter teks (report_id 781)",
}

SIGNED = "value * (CASE sign_type WHEN '-' THEN -1 ELSE 1 END)"

SQL_NERACA = """
WITH n AS (
    SELECT report_id, bank_id, period_date,
        MAX(CASE WHEN metric_alias = 'total_assets' THEN value END) as aset,
        MAX(CASE WHEN metric_alias = 'total_liabilities_and_equity' THEN value END) as pasiva
    FROM financial_data
    WHERE (? IS NULL OR period_date = ?)
    GROUP BY report_id, bank_id, period_date
)
SELECT b.bank_name, n.period_date,
    'aset=' + COALESCE(CAST(n.aset AS varchar(40)), 'NULL') + ' pasiva=' + COALESCE(CAST(n.pasiva AS varchar(40)), 'NULL')
FROM n JOIN banks b ON b.bank_id = n.bank_id
WHERE n.aset IS NULL OR n.pasiva IS NULL OR n.aset <> n.pasiva
ORDER BY n.period_date, b.bank_name
"""


SQL_LABA = f"""
WITH s AS (
  SELECT report_id, bank_id, period_date,
    MAX(CASE WHEN metric_alias = 'profit_before_tax' THEN {SIGNED} END) AS pbt,
    MAX(CASE WHEN metric_alias = 'income_tax' THEN {SIGNED} END) AS pajak,
    MAX(CASE WHEN metric_alias = 'current_tax_expense' THEN {SIGNED} END) AS kini,
    MAX(CASE WHEN metric_alias = 'deferred_tax_income_expense' THEN {SIGNED} END) AS tangguhan,
    MAX(CASE WHEN metric_alias = 'net_profit' THEN {SIGNED} END) AS laba
  FROM financial_data
  WHERE (? IS NULL OR period_date = ?)
  GROUP BY report_id, bank_id, period_date
), t AS (
  SELECT *, CASE WHEN COALESCE(pajak, 0) <> 0 THEN pajak
                 ELSE COALESCE(kini, 0) + COALESCE(tangguhan, 0) END AS pajak_total
  FROM s
)
SELECT b.bank_name, t.period_date,
        'pbt=' + COALESCE(CAST(t.pbt AS varchar(40)), 'NULL') + ' pajak=' + CAST(t.pajak_total AS varchar(40))
       + ' laba=' + COALESCE(CAST(t.laba AS varchar(40)), 'NULL')
FROM t JOIN banks b ON b.bank_id = t.bank_id
WHERE t.pbt IS NULL OR t.laba IS NULL OR ABS((t.pbt + t.pajak_total) - t.laba) > 1
"""

SQL_LABEL_LEAKING = """
    SELECT b.bank_name, fd.period_date, fd.metric_alias, fd.raw_text
    FROM financial_data fd JOIN banks b ON b.bank_id = fd.bank_id
    WHERE fd.metric_alias IN ('other_commitment_receivables','other_commitment_obligations',
        'other_accrued_income','other_contingent_receivables','other_contingent_obligations',
        'other_non_reclassifiable_oci','other_reclassifiable_oci',
        'other_additional_paid_in_capital','other_fund_distribution_income')
    AND (? IS NULL OR fd.period_date = ?)
    ORDER BY fd.period_date, b.bank_name
"""

LEAKING_RE = re.compile(r"[A-Z]{5,}")

def leaking_label(rows):
    return [(b, p, f"{a} | {t}") for b, p, a, t in rows
            if t is not None and LEAKING_RE.search(t)]

SQL_ELIGIBLE_METRIC = """
    SELECT b.bank_name, fr.period_date, m.metric_alias
    FROM financial_reports fr
    JOIN banks b ON b.bank_id = fr.bank_id
    JOIN bank_metric_mapping m ON m.bank_id = fr.bank_id AND m.is_applicable = 1
    WHERE fr.status = 'parsed'
    AND (? IS NULL OR fr.period_date = ?)
    AND NOT EXISTS (SELECT 1 FROM financial_data fd
                    WHERE fd.report_id = fr.report_id AND fd.metric_alias = m.metric_alias)
    ORDER BY b.bank_name, fr.period_date, m.metric_alias
"""

SQL_EMPTY_REPORT = """
    SELECT b.bank_name, fr.period_date, fr.status
    FROM financial_reports fr JOIN banks b ON b.bank_id = fr.bank_id
    WHERE NOT EXISTS (SELECT 1 FROM financial_data fd WHERE fd.report_id = fr.report_id)
    AND (? IS NULL OR fr.period_date = ?)
    ORDER BY fr.period_date, b.bank_name
"""

SQL_PEMULIHAN = f"""
SELECT b.bank_name, d.period_date,
    MAX(CASE WHEN d.metric_alias = 'net_other_operating_income' THEN {SIGNED} END) AS net_other,
    SUM(CASE WHEN mm.category IN ('Operating Income', 'Operating Expense')
              AND d.metric_alias NOT IN (
                  'interest_income', 'interest_expense', 'net_interest_income',
                  'net_other_operating_income', 'operating_profit_loss',
                  'fund_distribution_income', 'profit_distribution_to_investment_fund_owners',
                  'non_profit_sharing_distribution', 'profit_sharing_distribution',
                  'net_income_after_profit_distribution',
                  'receivable_income', 'murabahah_income', 'Istishna_income',
                  'multijasa_income', 'ujrah_income', 'other_receivable_income',
                  'profit_sharing_income', 'mudharabah_income', 'musyarakah_income',
                  'other_profit_sharing_income', 'rental_income',
                  'other_fund_distribution_income', 'mudharabah_muqayyadah_income'
              )
             THEN {SIGNED} ELSE 0 END) AS calc_other,
    MAX(CASE WHEN d.metric_alias = 'impairment_loss_recovery' THEN {SIGNED} END) AS imp_fin,
    MAX(CASE WHEN d.metric_alias = 'other_non_financial_asset_impairment' THEN {SIGNED} END) AS imp_nonfin
FROM financial_data d
JOIN banks b ON b.bank_id = d.bank_id
JOIN master_metrics mm ON mm.metric_alias = d.metric_alias
WHERE (? IS NULL OR d.period_date = ?)
GROUP BY b.bank_name, d.period_date
ORDER BY d.period_date, b.bank_name
"""


def cek_pemulihan(rows):
    temuan = []
    for bank, period, net_other, calc_other, imp_fin, imp_nonfin in rows:
        if net_other is None or calc_other is None:
            continue
        diff = net_other - calc_other
        if abs(diff) <= 1:
            continue
        for alias, imp in (
            ("impairment_loss_recovery", imp_fin),
            ("other_non_financial_asset_impairment",imp_nonfin),):
            if imp and abs(diff + 2 * imp) <= 1:
                arah = "seharusnya +" if imp < 0 else "seharusnya -"
                temuan.append((
                    bank,
                    period,
                    f"{alias}={imp} ({arah}) | net_other={net_other} calc={calc_other} diff={diff}",
                ))
    return temuan


def empty_report(rows):
    return [(b, p, s) for b, p, s in rows if (b, p) not in LAPORAN_TIDAK_TERBACA]


def setup_logging():
    LOG_DIR.mkdir(exist_ok=True)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    fh = logging.FileHandler(LOG_DIR / "validate.log", mode="a", encoding="utf-8")
    fh.setFormatter(fmt)
    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    logger.setLevel(logging.INFO)
    logger.addHandler(fh)
    logger.addHandler(ch)


def fetch(cur, sql, month):
    cur.execute(sql, (month,) * sql.count("?"))
    return cur.fetchall()


NON_OP_OLD = "other_non_operating_income_expense"
NON_OP_NEW = {"non_operating_income", "non_operating_expense"}

def not_eligible_metric(rows):
    missing_per_report = {}
    for bank, period, alias in rows:
        missing_per_report.setdefault((bank, period), set()).add(alias)

    result = []
    for bank, period, alias in rows:
        start = eligible_metric.get((bank, alias))
        if start is not None and period >= start:
            continue
        missing = missing_per_report[(bank, period)]
        if alias in NON_OP_NEW and NON_OP_OLD not in missing:
            continue
        if alias == NON_OP_OLD and not NON_OP_NEW.issubset(missing):
            continue
        result.append((bank, period, alias))
    return result

def run_rules(cur, month):
    return [
        ("neraca", fetch(cur, SQL_NERACA, month)),
        ("laba", fetch(cur, SQL_LABA, month)),
        ("leaking_label", leaking_label(fetch(cur, SQL_LABEL_LEAKING, month))),
        ("metric_hilang", not_eligible_metric(fetch(cur, SQL_ELIGIBLE_METRIC, month))),
        ("laporan_kosong", empty_report(fetch(cur, SQL_EMPTY_REPORT, month))),
        ("cek_pemulihan", cek_pemulihan(fetch(cur, SQL_PEMULIHAN, month))),
    ]


def main():
    ap = argparse.ArgumentParser(description="Validasi data dari financial_data")
    ap.add_argument("--month", help="filter satu periode, contoh : 2026-08-31")
    args = ap.parse_args()

    setup_logging()
    conn = get_connection()
    try:
        cur = conn.cursor()
        rules = run_rules(cur, args.month)
        cur.close()
    finally:
        conn.close()

    total = 0
    for nama, rows in rules:
        if not rows:
            logger.info("Approved %s", nama)
            continue
        logger.warning("Failed %s: %d temuan", nama, len(rows))
        for baris in rows:
            logger.warning("  %s", " | ".join(str(x) for x in baris))
        total += len(rows)

    logger.info("Selesai. Total temuan: %d", total)
    sys.exit(1 if total else 0)

if __name__ == "__main__":
    main()