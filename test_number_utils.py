import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "parsers"))
from number_utils import get_sign_type #type: ignore
from main import apply_sign_convention #type: ignore


def test_pemulihan_double_negatif_jadi_positif():
    raw = "Beban (pemulihan) kerugian penurunan nilai aset keuangan (impairment) -/- (1.651)"
    assert get_sign_type("impairment_loss_recovery", raw, raw, "Aladin") == "+"


def test_pemulihan_non_keuangan_double_negatif_jadi_positif():
    raw = "Beban (pemulihan) kerugian penurunan nilai aset lainnya (non keuangan) -/- (500)"
    assert get_sign_type("other_non_financial_asset_impairment", raw, raw, "BSI") == "+"


def test_pemulihan_tanpa_kurung_tetap_negatif():
    raw = "Beban (pemulihan) kerugian penurunan nilai aset keuangan (impairment) -/- 14.711"
    assert get_sign_type("impairment_loss_recovery", raw, raw, "Aladin") == "-"


def test_pemulihan_kurung_tanpa_slash_tetap_negatif():
    raw = "Beban (pemulihan) kerugian penurunan nilai aset keuangan (impairment) (92,989)"
    assert get_sign_type("impairment_loss_recovery", raw, raw, "UOB") == "-"


def test_pemulihan_btpn_syariah_tetap_negatif():
    raw = "Beban (pemulihan) kerugian penurunan nilai aset keuangan (impairment) -/- (44.811)"
    assert get_sign_type("impairment_loss_recovery", raw, raw, "BTPN Syariah") == "-"


def test_pajak_dan_kontra_aset_double_negatif_tetap_negatif():
    raw_pajak = "Taksiran pajak tahun berjalan -/- (619,615)"
    raw_susut = "Akumulasi penyusutan aset tetap dan inventaris -/- (1.800.237)"
    raw_ckpn = "Cadangan kerugian penurunan nilai aset keuangan -/- (853.081)"
    assert get_sign_type("current_tax_expense", raw_pajak, raw_pajak, "BNI") == "-"
    assert get_sign_type("accumulated_depreciation_fixed_assets", raw_susut, raw_susut, "Bank Mega") == "-"
    assert get_sign_type("impairment_allowance", raw_ckpn, raw_ckpn, "Bank Mega") == "-"


def test_pemulihan_default_bank_kosong():
    raw_pos = "Beban (pemulihan) kerugian penurunan nilai aset keuangan (impairment) -/- (1.651)"
    raw_neg = "Beban (pemulihan) kerugian penurunan nilai aset keuangan (impairment) -/- 1.651"
    assert get_sign_type("impairment_loss_recovery", raw_pos, raw_pos) == "+"
    assert get_sign_type("impairment_loss_recovery", raw_neg, raw_neg) == "-"


def test_mandiri_operational_risk_loss_double_negatif_jadi_positif():
    raw = "Kerugian terkait risiko operasional -/- (620)"
    base = get_sign_type("operational_risk_loss", raw, raw, "Mandiri")
    assert apply_sign_convention("Mandiri", "operational_risk_loss", raw, base) == "+"


def test_mandiri_operational_risk_loss_tanpa_kurung_tetap_negatif():
    for raw in (
        "Kerugian terkait risiko operasional -/- 5.740",
        "Kerugian terkait risiko operasional 6.455",
    ):
        base = get_sign_type("operational_risk_loss", raw, raw, "Mandiri")
        assert apply_sign_convention("Mandiri", "operational_risk_loss", raw, base) == "-"


def test_btpn_syariah_operational_risk_loss_double_negatif_tetap_negatif():
    raw = "Kerugian terkait risiko operasional -/- (554)"
    base = get_sign_type("operational_risk_loss", raw, raw, "BTPN Syariah")
    assert apply_sign_convention("BTPN Syariah", "operational_risk_loss", raw, base) == "-"
