import pytest
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent / "parsers"))
from parsers.numbering_map import assign_numbers, item_positions, record_blank_out, compute_numbers, build_nomor_json
from datetime import date

# butir: (bagian, nomor, start, end) di teks gabungan, urut menurut start
ITEMS = [
    ("LIABILITAS", "1.a", 100, 115),
    ("LIABILITAS", "2.a", 200, 215),
    ("ASET", "9.c", 300, 309),
    ("ASET", "15", 400, 440),
]


def test_posisi_tepat_dapat_nomor():
    hasil = assign_numbers([("giro", "Liabilities", 200)], ITEMS)
    assert hasil == {"giro": ("LIABILITAS", "2.a")}


def test_label_di_dalam_butir_tanpa_nomor():
    # seperti a21 di BTPN Oktober: label 'lainnya' ada di ekor 'Piutang lainnya'
    hasil = assign_numbers([("other_profit_sharing_financing", "Financing", 305)], ITEMS)
    assert hasil == {}


def test_baris_setelah_butir_tanpa_nomor():
    # seperti 'Termin istishna' di bawah ASET 15: di luar [start, end) butir
    hasil = assign_numbers([("istishna_progress_billing", "Financing", 450)], ITEMS)
    assert hasil == {}


def test_kategori_laba_rugi_tanpa_nomor_walau_tepat():
    # seperti a97 di BTPN Oktober: mendarat tepat di ASET 9.c, tetapi kategorinya laba rugi
    hasil = assign_numbers([("other_receivable_income", "Operating Income", 300)], ITEMS)
    assert hasil == {}


def test_kategori_tidak_dicocokkan_ke_bagian():
    # seperti minority_interest: kategori Equity, butir LIABILITAS 14, tetap bernomor
    items = ITEMS + [("LIABILITAS", "14", 500, 540)]
    hasil = assign_numbers([("minority_interest", "Equity", 500)], items)
    assert hasil == {"minority_interest": ("LIABILITAS", "14")}


def test_sebelum_butir_pertama_tanpa_nomor():
    assert assign_numbers([("x", "Assets", 10)], ITEMS) == {}


def _modul_palsu():
    # meniru extractor.blank_out: ganti text[start:end] dengan spasi sepanjang sama
    return SimpleNamespace(
        blank_out=lambda text, start, end: text[:start] + " " * (end - start) + text[end:]
    )


def test_rekam_blank_out_mencatat_posisi_dan_memulihkan():
    modul = _modul_palsu()
    asli = modul.blank_out
    with record_blank_out(modul) as calls:
        hasil = modul.blank_out("abcdef", 1, 3)
    assert hasil == "a  def"
    assert calls == [(1, 3)]
    assert modul.blank_out is asli


def test_rekam_blank_out_memulihkan_setelah_galat():
    modul = _modul_palsu()
    asli = modul.blank_out
    with pytest.raises(ValueError):
        with record_blank_out(modul):
            raise ValueError("galat buatan")
    assert modul.blank_out is asli


def _bersih(rest):
    # pengganti clean_text([rest]).strip(): ringkas spasi berlebih
    return " ".join(rest.split())


def test_posisi_butir_penunjuk_maju_untuk_label_sama():
    # seperti 'Lainnya -' di ASET 9.c dan EKUITAS 16.e
    text = "Lainnya - Giro 10 Lainnya -"
    numbered = [("ASET", "9.c", "Lainnya -"), ("EKUITAS", "16.e", "Lainnya -")]
    assert item_positions(numbered, text, _bersih) == [
        ("ASET", "9.c", 0, 9),
        ("EKUITAS", "16.e", 18, 27),
    ]


def test_posisi_butir_buang_yang_tidak_ditemukan():
    text = "Kas 5 Giro 10"
    numbered = [("ASET", "1", "Kas 5"), ("ASET", "2", "Tidak ada"), ("ASET", "3", "Giro 10")]
    assert item_positions(numbered, text, _bersih) == [
        ("ASET", "1", 0, 5),
        ("ASET", "3", 6, 13),
    ]


def test_posisi_butir_memakai_fungsi_bersihkan():
    # rest mentah berspasi ganda; di teks gabungan sudah satu spasi
    text = "Kas 5"
    numbered = [("ASET", "1", "  Kas    5  ")]
    assert item_positions(numbered, text, _bersih) == [("ASET", "1", 0, 5)]


def test_posisi_butir_lewati_sisa_kosong():
    # butir tanpa teks (setelah dibersihkan kosong) tidak boleh jadi butir panjang nol
    text = "Kas 5 Giro 10"
    numbered = [("ASET", "1", "Kas 5"), ("ASET", "2", "   "), ("ASET", "3", "Giro 10")]
    assert item_positions(numbered, text, _bersih) == [
        ("ASET", "1", 0, 5),
        ("ASET", "3", 6, 13),
    ]

def _hasil_tepat(text, lookup, bank_name):
    # fake extract_metrics: 'giro' cocok tepat di awal teks, memanggil blank_out sekali
    modul_saat_ini.blank_out(text, 0, 5)
    return [(1, "giro", 10, "Giro 10")]


def _hasil_kurang_panggilan(text, lookup, bank_name):
    # fake extract_metrics: mengaku 2 hasil non-fallback tapi hanya 1 panggilan blank_out
    modul_saat_ini.blank_out(text, 0, 5)
    return [(1, "giro", 10, "Giro 10"), (2, "tabungan", 20, "Tabungan 20")]


def _hasil_dengan_fallback(text, lookup, bank_name):
    # fallback tidak memanggil blank_out dan tidak dihitung dalam pemeriksaan jumlah
    modul_saat_ini.blank_out(text, 0, 5)
    return [
        (1, "giro", 10, "Giro 10"),
        (2, "current_tax_expense", None, "[fallback ordinal-1] Pajak penghasilan: -"),
    ]


modul_saat_ini = None


def _buat_modul(fake_extract):
    global modul_saat_ini
    modul_saat_ini = SimpleNamespace(
        extract_metrics=fake_extract,
        blank_out=lambda text, start, end: text[:start] + " " * (end - start) + text[end:],
    )
    return modul_saat_ini


def test_compute_numbers_posisi_tepat():
    modul = _buat_modul(_hasil_tepat)
    text = "Giro 10"
    numbered = [("LIABILITAS", "1.a", "Giro 10")]
    hasil = compute_numbers(modul, text, [], "BSI", {"giro": "Liabilities"}, numbered, _bersih)
    assert hasil == {"giro": ("LIABILITAS", "1.a")}


def test_compute_numbers_jumlah_tidak_sama_mengembalikan_none():
    modul = _buat_modul(_hasil_kurang_panggilan)
    text = "Giro 10"
    numbered = [("LIABILITAS", "1.a", "Giro 10")]
    hasil = compute_numbers(
        modul, text, [], "BSI",
        {"giro": "Liabilities", "tabungan": "Liabilities"}, numbered, _bersih,
    )
    assert hasil is None


def test_compute_numbers_fallback_tidak_dihitung_dalam_pemeriksaan_jumlah():
    modul = _buat_modul(_hasil_dengan_fallback)
    text = "Giro 10"
    numbered = [("LIABILITAS", "1.a", "Giro 10")]
    hasil = compute_numbers(
        modul, text, [], "BSI",
        {"giro": "Liabilities", "current_tax_expense": "Profit or Loss"},
        numbered, _bersih,
    )
    assert hasil == {"giro": ("LIABILITAS", "1.a")}


def test_compute_numbers_memulihkan_blank_out_asli_setelah_selesai():
    modul = _buat_modul(_hasil_tepat)
    asli = modul.blank_out
    compute_numbers(modul, "Giro 10", [], "BSI", {"giro": "Liabilities"},
                     [("LIABILITAS", "1.a", "Giro 10")], _bersih)
    assert modul.blank_out is asli


def test_build_nomor_json_struktur_nested():
    hasil = build_nomor_json([
        ("BSI", date(2026, 8, 1), {"giro": ("LIABILITAS", "1.a"), "cash": ("ASET", "1")}),
    ])
    assert hasil == {
        "BSI": {"2026-08-01": {
            "giro": {"bagian": "LIABILITAS", "nomor": "1.a"},
            "cash": {"bagian": "ASET", "nomor": "1"},
        }}
    }


def test_build_nomor_json_beberapa_bank_dan_periode():
    hasil = build_nomor_json([
        ("BSI", date(2026, 8, 1), {"cash": ("ASET", "1")}),
        ("BSI", date(2026, 10, 1), {"cash": ("ASET", "1")}),
        ("Aladin", date(2026, 8, 1), {"cash": ("ASET", "1")}),
    ])
    assert set(hasil) == {"BSI", "Aladin"}
    assert set(hasil["BSI"]) == {"2026-08-01", "2026-10-01"}


def test_build_nomor_json_periode_ditolak_dilewati():
    # compute_numbers return None (jumlah panggilan tidak cocok) atau file gambar
    hasil = build_nomor_json([
        ("Mega Syariah", date(2026, 1, 1), None),
        ("BSI", date(2026, 8, 1), {"cash": ("ASET", "1")}),
    ])
    assert "Mega Syariah" not in hasil
    assert "BSI" in hasil


def test_build_nomor_json_periode_tanpa_nomor_tetap_ada_kosong():
    hasil = build_nomor_json([("BSI", date(2026, 8, 1), {})])
    assert hasil == {"BSI": {"2026-08-01": {}}}


# butir non-neraca: (bagian, nomor, start, end)
ITEMS_NON_NERACA = [
    ("PENDAPATAN DAN BEBAN OPERASIONAL", "A.1", 100, 115),
    ("PENDAPATAN DAN BEBAN NON OPERASIONAL", "2", 200, 215),
    ("PENGHASILAN KOMPREHENSIF LAIN", "a", 300, 310),
    ("LAPORAN KOMITMEN DAN KONTINJENSI", "II.1", 400, 420),
    ("DANA INVESTASI", "13", 500, 510),
]


def test_laba_rugi_di_bagian_laba_rugi_dapat_nomor():
    hasil = assign_numbers(
        [
            ("interest_income", "Operating Income", 100),
            ("other_non_operating", "Non Operating Income & Expense", 200),
            ("revaluation_oci", "Other Comprehensive Income", 300),
        ],
        ITEMS_NON_NERACA,
    )
    assert hasil == {
        "interest_income": ("PENDAPATAN DAN BEBAN OPERASIONAL", "A.1"),
        "other_non_operating": ("PENDAPATAN DAN BEBAN NON OPERASIONAL", "2"),
        "revaluation_oci": ("PENGHASILAN KOMPREHENSIF LAIN", "a"),
    }


def test_komitmen_di_bagian_komitmen_dapat_nomor():
    hasil = assign_numbers([("unused_credit_commitments", "Commitments & Contingencies", 400)], ITEMS_NON_NERACA)
    assert hasil == {"unused_credit_commitments": ("LAPORAN KOMITMEN DAN KONTINJENSI", "II.1")}


def test_komitmen_salah_bagian_tanpa_nomor():
    # seperti accrued_profit_sharing_income di BTPN Oktober: mendarat tepat di bagian laba rugi
    hasil = assign_numbers([("accrued_profit_sharing_income", "Commitments & Contingencies", 100)], ITEMS_NON_NERACA)
    assert hasil == {}


def test_neraca_di_bagian_laba_rugi_tanpa_nomor():
    hasil = assign_numbers([("cash", "Assets", 100)], ITEMS_NON_NERACA)
    assert hasil == {}


def test_liabilitas_di_bagian_dana_investasi_tetap_bernomor():
    # profit_sharing_investment_funds (Liabilities) di bagian DANA INVESTASI
    hasil = assign_numbers([("profit_sharing_investment_funds", "Liabilities", 500)], ITEMS_NON_NERACA)
    assert hasil == {"profit_sharing_investment_funds": ("DANA INVESTASI", "13")}
