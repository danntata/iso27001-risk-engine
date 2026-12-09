"""Unit tests for scoring, suggestions, the register and the SoA."""
import io

import openpyxl
import pytest
from sqlalchemy import select

from risk_engine.annex_a import ANNEX_A, THEMES, sort_key
from risk_engine.db import init_db, make_engine
from risk_engine.models import Asset, Control, Risk, Threat
from risk_engine.register import department_heatmap, matrix_counts, risk_register
from risk_engine.scoring import AppliedControl, risk_level, risk_value, score
from risk_engine.seed import RISKS, seed
from risk_engine.soa import build_soa, soa_summary, soa_to_excel, validate_soa
from risk_engine.suggest import SUGGESTIONS, THREAT_CATEGORIES, suggest_controls

IMPL = "Implemented"


@pytest.fixture()
def session():
    factory = init_db(make_engine("sqlite://"))
    with factory() as s:
        yield s


@pytest.fixture()
def seeded(session):
    seed(session)
    return session


# --- Annex A reference data ----------------------------------------------------
def test_annex_a_has_93_controls_in_4_themes():
    assert len(ANNEX_A) == 93
    counts = {t: sum(c.theme == t for c in ANNEX_A) for t in THEMES.values()}
    assert counts == {"Organizational": 37, "People": 8, "Physical": 14, "Technological": 34}


def test_annex_a_ids_unique_and_contiguous():
    ids = [c.id for c in ANNEX_A]
    assert len(set(ids)) == 93
    assert ids == sorted(ids, key=sort_key)
    assert ids[0] == "5.1" and ids[-1] == "8.34"


# --- Scoring ------------------------------------------------------------------
@pytest.mark.parametrize("score_, level", [(1, "Low"), (4, "Low"), (5, "Medium"), (9, "Medium"),
                                           (10, "High"), (16, "High"), (20, "Critical"),
                                           (25, "Critical")])
def test_risk_level_bands(score_, level):
    assert risk_level(score_) == level


@pytest.mark.parametrize("lik, imp", [(0, 3), (6, 3), (3, 0), (3, 6)])
def test_risk_value_rejects_out_of_scale(lik, imp):
    with pytest.raises(ValueError):
        risk_value(lik, imp)


def test_inherent_equals_residual_without_controls():
    s = score(4, 5)
    assert s.inherent == s.residual == 20


def test_preventive_reduces_likelihood_detective_reduces_impact():
    s = score(4, 5, [AppliedControl("preventive", IMPL), AppliedControl("detective", IMPL)])
    assert (s.residual_likelihood, s.residual_impact) == (3, 4)
    assert s.residual == 12 and s.reduction_pct == 40.0


def test_partial_controls_count_half_and_round_down():
    one_partial = score(4, 4, [AppliedControl("preventive", "Partially implemented")])
    two_partial = score(4, 4, [AppliedControl("preventive", "Partially implemented")] * 2)
    assert one_partial.residual_likelihood == 4
    assert two_partial.residual_likelihood == 3


def test_planned_controls_give_no_credit():
    assert score(5, 5, [AppliedControl("preventive", "Planned")] * 5).residual == 25


def test_reduction_is_capped_and_never_below_one():
    many = [AppliedControl("preventive", IMPL)] * 10 + [AppliedControl("corrective", IMPL)] * 10
    assert score(5, 5, many).residual == 9      # capped at 2 levels each
    assert score(1, 2, many).residual == 1      # floor of 1 per dimension


# --- Suggestions --------------------------------------------------------------
def test_every_category_has_valid_suggestions():
    valid = {c.id for c in ANNEX_A}
    for cat in THREAT_CATEGORIES:
        ids = suggest_controls(cat)
        assert ids and set(ids) <= valid, cat
    assert set(SUGGESTIONS) == set(THREAT_CATEGORIES)


def test_data_loss_suggests_dlp_and_masking_first():
    assert suggest_controls("Data Loss / Leakage", limit=2) == ["8.12", "8.11"]


def test_unknown_category_returns_empty():
    assert suggest_controls("Alien invasion") == []


# --- Persistence / register ---------------------------------------------------
def test_init_db_loads_controls_idempotently(session):
    assert len(session.scalars(select(Control)).all()) == 93
    init_db(session.get_bind())
    assert len(session.scalars(select(Control)).all()) == 93


def test_seed_only_once(seeded):
    assert seed(seeded) is False
    assert len(seeded.scalars(select(Risk)).all()) == len(RISKS)


def test_register_columns_and_consistency(seeded):
    reg = risk_register(seeded)
    assert len(reg) == len(RISKS)
    assert (reg["Inherent"] == reg["L"] * reg["I"]).all()
    assert (reg["Residual"] <= reg["Inherent"]).all()
    assert reg["Ref"].iloc[0] == "R-001"


def test_excluded_control_gives_no_residual_credit(session):
    asset = Asset(name="A", type="Software", department="IT Operations", owner="o", criticality=3)
    threat = Threat(name="T", category="Ransomware / Malware")
    ctrl = session.get(Control, "8.7")
    ctrl.status = IMPL
    risk = Risk(asset=asset, threat=threat, likelihood=4, impact=4, owner="o", controls=[ctrl])
    session.add(risk)
    session.commit()
    assert risk.scoring.residual_likelihood == 3
    ctrl.applicable = False
    assert risk.scoring.residual_likelihood == 4


def test_matrix_counts_sum_to_total(seeded):
    reg = risk_register(seeded)
    assert matrix_counts(reg).to_numpy().sum() == len(reg)
    assert matrix_counts(reg, residual=True).to_numpy().sum() == len(reg)


def test_department_heatmap(seeded):
    hm = department_heatmap(risk_register(seeded))
    assert list(hm.columns) == ["Low", "Medium", "High", "Critical"]
    assert hm.to_numpy().sum() == len(RISKS)


def test_asset_delete_cascades_to_risks(seeded):
    asset = seeded.scalars(select(Asset).where(Asset.name == "HR case files")).one()
    seeded.delete(asset)
    seeded.commit()
    assert len(risk_register(seeded)) == len(RISKS) - 2


# --- Statement of Applicability -----------------------------------------------
def test_soa_lists_all_93_controls(seeded):
    soa = build_soa(seeded)
    assert len(soa) == 93
    assert soa["Control"].iloc[0] == "A.5.1"


def test_soa_exclusions_are_justified(seeded):
    soa = build_soa(seeded)
    excluded = soa[soa["Applicable"] == "No"]
    assert set(excluded["Control"]) == {"A.8.30", "A.7.12"}
    assert excluded["Justification for exclusion"].str.len().gt(20).all()
    assert (excluded["Implementation status"] == "N/A").all()


def test_soa_links_risks(seeded):
    row = build_soa(seeded).set_index("Control").loc["A.8.12"]
    assert "R-002" in row["Treats risks"]
    assert row["Justification for inclusion"].startswith("Risk treatment")


def test_validate_flags_seeded_observations_only(seeded):
    issues = validate_soa(seeded)
    assert {i.control for i in issues} == {"7.9", "7.13"}
    assert all(i.severity == "Observation" for i in issues)


def test_validate_catches_unjustified_and_contradictory_exclusion(seeded):
    ctrl = seeded.get(Control, "8.13")  # treats several risks
    ctrl.applicable, ctrl.exclusion_justification = False, ""
    msgs = {i.message.split(" ")[0] for i in validate_soa(seeded) if i.control == "8.13"}
    assert msgs == {"Excluded"}
    assert len([i for i in validate_soa(seeded) if i.control == "8.13"]) == 2


def test_soa_summary_adds_up(seeded):
    s = soa_summary(build_soa(seeded))
    assert s["total"] == 93 and s["applicable"] + s["excluded"] == 93
    assert s["implemented"] + s["partial"] + s["planned"] == s["applicable"]


def test_soa_excel_export(seeded):
    data = soa_to_excel(build_soa(seeded), "Test Org")
    ws = openpyxl.load_workbook(io.BytesIO(data)).active
    assert "Statement of Applicability" in ws["A1"].value
    assert ws["A5"].value == "A.5.1"
    assert ws.max_row == 93 + 4
