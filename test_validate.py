from datetime import date
from validate import cek_pemulihan, not_eligible_metric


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
