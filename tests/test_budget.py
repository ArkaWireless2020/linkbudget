import math

import pytest

from linkbudget.budget import LinkBudget, eirp_dbm, fspl_db, received_power_dbm


def test_fspl_reference_value():
    # 1 km at 2400 MHz is about 100.04 dB
    assert fspl_db(1, 2400) == pytest.approx(100.04, abs=0.01)


def test_fspl_doubles_distance_adds_6db():
    assert fspl_db(2, 5800) - fspl_db(1, 5800) == pytest.approx(20 * math.log10(2))


@pytest.mark.parametrize("d,f", [(0, 2400), (-1, 2400), (1, 0)])
def test_fspl_rejects_non_positive(d, f):
    with pytest.raises(ValueError):
        fspl_db(d, f)


def test_eirp():
    assert eirp_dbm(20, 15, 2) == 33


def test_received_power():
    assert received_power_dbm(33, 120, 15, 1, 2) == -75


def test_link_budget_margin():
    link = LinkBudget(
        freq_mhz=5800,
        distance_km=10,
        tx_power_dbm=20,
        tx_gain_dbi=23,
        rx_gain_dbi=23,
        rx_sensitivity_dbm=-80,
    )
    assert link.path_loss_db == pytest.approx(127.71, abs=0.01)
    assert link.rx_power_dbm == pytest.approx(-61.71, abs=0.01)
    assert link.fade_margin_db == pytest.approx(18.29, abs=0.01)
    assert link.closes(15)
    assert not link.closes(20)
