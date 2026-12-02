import pytest
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent / "parsers"))
from numbering_map import assign_numbers, item_positions, record_blank_out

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