from data_access import _samarkan_path

def test_path_windows_jadi_nama_file():
    teks = r"File tidak ada: C:\Users\Doni\downloads\Mega\laporan.pdf"
    assert _samarkan_path(teks) == "File tidak ada: laporan.pdf"


def test_none_dikembalikan_apa_adanya():
    assert _samarkan_path(None) is None


def test_teks_tanpa_path_tidak_berubah():
    assert _samarkan_path("Teks scan kosong") == "Teks scan kosong"


def test_dua_path_dalam_satu_teks():
    teks = r"A: C:\x\a.pdf dan B: D:\y\z\b.pdf"
    assert _samarkan_path(teks) == "A: a.pdf dan B: b.pdf"



def test_beri_nama_metrik_hanya_untuk_metric_hilang():
    import pandas as pd
    from data_access import naming_metric

    df = pd.DataFrame(
        [
            ("metric_hilang", "Aladin", "2026-10-31", "lease_financing"),
            ("neraca", "Aladin", "2026-10-31", "aset=1 pasiva=NULL"),
            ("metric_hilang", "Aladin", "2026-10-31", "alias_tak_dikenal"),
        ],
        columns=["rule", "bank_name", "period_date", "detail"],
    )
    hasil = naming_metric(df, {"lease_financing": "Pembiayaan sewa"})
    assert hasil["detail"].tolist() == [
        "Pembiayaan sewa (lease_financing)",
        "aset=1 pasiva=NULL",
        "alias_tak_dikenal",
    ]


def test_load_nomor_metrik_file_tidak_ada(tmp_path):
    from data_access import load_metric_number

    assert load_metric_number(tmp_path / "tidak_ada.json") == {}


def test_load_nomor_metrik_membaca_json(tmp_path):
    import json
    from data_access import load_metric_number

    p = tmp_path / "nomor.json"
    isi = {"BSI": {"2026-08-31": {"cash": {"bagian": "ASET", "nomor": "1"}}}}
    p.write_text(json.dumps(isi), encoding="utf-8")
    assert load_metric_number(p) == isi


def test_attach_nomor_menambahkan_kolom_bagian_dan_nomor():
    from datetime import date
    import pandas as pd
    from data_access import attach_number

    df = pd.DataFrame(
        {"metric_alias": ["cash", "giro", "total_assets"], "value": [10, 20, 30]}
    )
    nomor_map = {
        "BSI": {
            "2026-08-31": {
                "cash": {"bagian": "ASET", "nomor": "1"},
                "giro": {"bagian": "LIABILITAS", "nomor": "2.a"},
            }
        }
    }
    hasil = attach_number(df, nomor_map, "BSI", date(2026, 8, 31))
    assert hasil["bagian"].tolist() == ["ASET", "LIABILITAS", "-"]
    assert hasil["nomor"].tolist() == ["1", "2.a", "-"]
    assert "bagian" not in df.columns


def test_attach_nomor_periode_tidak_ada_semua_strip():
    import pandas as pd
    from data_access import attach_number

    df = pd.DataFrame({"metric_alias": ["cash", "giro"]})
    hasil = attach_number(df, {}, "Bank Mega Syariah", "2026-01-31")
    assert hasil["bagian"].tolist() == ["-", "-"]
    assert hasil["nomor"].tolist() == ["-", "-"]
