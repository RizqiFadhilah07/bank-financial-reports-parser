from datetime import date
import sqlite3
from validate import SQL_LABA, cek_pemulihan, not_eligible_metric


def test_pemulihan_seharusnya_positif_terdeteksi():
    rows = [("Aladin", date(2026, 8, 31), -39604, -42906, -1651, 0)]
    temuan = cek_pemulihan(rows)
    assert len(temuan) == 1
    assert temuan[0][0] == "Aladin"
    assert "impairment_loss_recovery" in temuan[0][2]
    assert "seharusnya +" in temuan[0][2]


def test_beban_dikira_pemulihan_terdeteksi():
    rows = [("BTPN Syariah", date(2026, 1, 31), -244177, -154555, 44811, 0)]
    temuan = cek_pemulihan(rows)
    assert len(temuan) == 1
    assert temuan[0][0] == "BTPN Syariah"
    assert "impairment_loss_recovery" in temuan[0][2]
    assert "seharusnya -" in temuan[0][2]


def test_pemulihan_non_keuangan_terbalik_terdeteksi():
    rows = [("BSI", date(2026, 8, 31), -10000, -11000, -5000, -500)]
    temuan = cek_pemulihan(rows)
    assert len(temuan) == 1
    assert "other_non_financial_asset_impairment" in temuan[0][2]
    assert "seharusnya +" in temuan[0][2]


def test_pemulihan_sudah_benar_lolos():
    rows = [
        ("Aladin", date(2026, 8, 31), -39604, -39604, 1651, 0),
        ("Bank Syariah Nasional", date(2026, 1, 31), -161664, -161663, -57934, 0),
    ]
    assert cek_pemulihan(rows) == []


def test_selisih_bukan_karena_pemulihan_tidak_false_positive():
    rows = [
        ("Aladin", date(2026, 10, 31), -54072, -54245, -7185, 0),
        ("BCA", date(2026, 10, 31), None, -6005504, -1000, 0),
    ]
    assert cek_pemulihan(rows) == []


def test_toleransi_pembulatan_satu_pada_deteksi():
    rows = [("Aladin", date(2026, 8, 31), -39605, -42906, -1651, 0)]
    temuan = cek_pemulihan(rows)
    assert len(temuan) == 1
    assert "seharusnya +" in temuan[0][2]



def test_non_op_format_lama_abaikan_dua_metrik_baru():
    rows = [
        ("BCA", date(2026, 8, 31), "non_operating_income"),
        ("BCA", date(2026, 8, 31), "non_operating_expense"),
    ]
    assert not_eligible_metric(rows) == []


def test_non_op_format_baru_abaikan_metrik_lama():
    rows = [("BCA", date(2026, 10, 31), "other_non_operating_income_expense")]
    assert not_eligible_metric(rows) == []


def test_non_op_format_baru_parsial_tetap_laporkan_yang_hilang():
    rows = [
        ("BCA", date(2026, 10, 31), "other_non_operating_income_expense"),
        ("BCA", date(2026, 10, 31), "non_operating_expense"),
    ]
    assert not_eligible_metric(rows) == [("BCA", date(2026, 10, 31), "non_operating_expense")]


def test_non_op_semua_hilang_tetap_dilaporkan():
    rows = [
        ("BCA", date(2026, 10, 31), "other_non_operating_income_expense"),
        ("BCA", date(2026, 10, 31), "non_operating_income"),
        ("BCA", date(2026, 10, 31), "non_operating_expense"),
    ]
    assert len(not_eligible_metric(rows)) == 3


def test_bms_okt_minority_dan_equity_diabaikan():
    rows = [
        ("Bank Mega Syariah", date(2026, 10, 31), "minority_interest"),
        ("Bank Mega Syariah", date(2026, 10, 31), "total_equity_attributable_to_owners"),
    ]
    assert not_eligible_metric(rows) == []


def test_bms_sebelum_okt_minority_tetap_dilaporkan():
    rows = [
        ("Bank Mega Syariah", date(2026, 9, 30), "minority_interest"),
    ]
    assert not_eligible_metric(rows) == rows


def _run_sql_laba(data_rows):
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()
    cur.execute("CREATE TABLE banks (bank_id INT, bank_name TEXT)")
    cur.execute(
        "CREATE TABLE financial_data "
        "(report_id INT, bank_id INT, period_date TEXT, metric_alias TEXT, value REAL, sign_type TEXT)"
    )
    cur.execute("INSERT INTO banks VALUES (1, 'Aladin')")
    cur.executemany("INSERT INTO financial_data VALUES (?, ?, ?, ?, ?, ?)", data_rows)
    cur.execute(SQL_LABA, (None, None))
    res = cur.fetchall()
    conn.close()
    return res


def test_sql_laba_toleransi_pembulatan_satu_lolos():
    rows = [
        (1, 1, "2026-10-31", "profit_before_tax", 45490.0, "+"),
        (1, 1, "2026-10-31", "income_tax", 3318.0, "+"),
        (1, 1, "2026-10-31", "net_profit", 48809.0, "+"),
    ]
    assert _run_sql_laba(rows) == []


def test_sql_laba_selisih_lebih_dari_satu_tetap_terdeteksi():
    rows = [
        (1, 1, "2026-10-31", "profit_before_tax", 45490.0, "+"),
        (1, 1, "2026-10-31", "income_tax", 3318.0, "+"),
        (1, 1, "2026-10-31", "net_profit", 48810.0, "+"),
    ]
    assert len(_run_sql_laba(rows)) == 1


def test_sql_laba_null_tetap_terdeteksi():
    rows = [
        (1, 1, "2026-10-31", "profit_before_tax", 45490.0, "+"),
        (1, 1, "2026-10-31", "income_tax", 3318.0, "+"),
    ]
    assert len(_run_sql_laba(rows)) == 1
