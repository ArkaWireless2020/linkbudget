"""Core link budget formulas.

All powers are in dBm, gains and losses in dB, distances in km and
frequencies in MHz.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


def fspl_db(distance_km: float, freq_mhz: float) -> float:
    """Free-space path loss (ITU-R P.525) in dB.

    FSPL = 20 log10(d_km) + 20 log10(f_MHz) + 32.44
    """
    if distance_km <= 0:
        raise ValueError("distance_km must be positive")
    if freq_mhz <= 0:
        raise ValueError("freq_mhz must be positive")
    return 20 * math.log10(distance_km) + 20 * math.log10(freq_mhz) + 32.44


def eirp_dbm(tx_power_dbm: float, tx_gain_dbi: float, tx_loss_db: float = 0.0) -> float:
    """Effective isotropic radiated power in dBm."""
    if tx_loss_db < 0:
        raise ValueError("tx_loss_db cannot be negative")
    return tx_power_dbm + tx_gain_dbi - tx_loss_db


def received_power_dbm(
    eirp: float,
    path_loss_db: float,
    rx_gain_dbi: float = 0.0,
    rx_loss_db: float = 0.0,
    other_losses_db: float = 0.0,
) -> float:
    """Power at the receiver input in dBm."""
    for name, value in (("rx_loss_db", rx_loss_db), ("other_losses_db", other_losses_db)):
        if value < 0:
            raise ValueError(f"{name} cannot be negative")
    return eirp - path_loss_db + rx_gain_dbi - rx_loss_db - other_losses_db


@dataclass(frozen=True)
class LinkBudget:
    """A point-to-point link."""

    freq_mhz: float
    distance_km: float
    tx_power_dbm: float
    tx_gain_dbi: float
    rx_gain_dbi: float
    rx_sensitivity_dbm: float
    tx_loss_db: float = 0.0
    rx_loss_db: float = 0.0
    other_losses_db: float = 0.0

    @property
    def path_loss_db(self) -> float:
        return fspl_db(self.distance_km, self.freq_mhz)

    @property
    def eirp_dbm(self) -> float:
        return eirp_dbm(self.tx_power_dbm, self.tx_gain_dbi, self.tx_loss_db)

    @property
    def rx_power_dbm(self) -> float:
        return received_power_dbm(
            self.eirp_dbm,
            self.path_loss_db,
            self.rx_gain_dbi,
            self.rx_loss_db,
            self.other_losses_db,
        )

    @property
    def fade_margin_db(self) -> float:
        """Received power above the receiver sensitivity."""
        return self.rx_power_dbm - self.rx_sensitivity_dbm

    def closes(self, required_margin_db: float = 0.0) -> bool:
        """True if the link has at least ``required_margin_db`` of margin."""
        return self.fade_margin_db >= required_margin_db

BOLTZMANN_J_PER_K = 1.380649e-23


def noise_floor_dbm(bandwidth_hz: float, noise_figure_db: float = 0.0, temp_k: float = 290.0) -> float:
    """Receiver noise floor in dBm: thermal noise kTB plus the noise figure.

    At 290 K this is about -174 dBm/Hz + 10 log10(B) + NF.
    """
    if bandwidth_hz <= 0:
        raise ValueError("bandwidth_hz must be positive")
    if temp_k <= 0:
        raise ValueError("temp_k must be positive")
    if noise_figure_db < 0:
        raise ValueError("noise_figure_db cannot be negative")
    noise_w = BOLTZMANN_J_PER_K * temp_k * bandwidth_hz
    return 10 * math.log10(noise_w * 1000) + noise_figure_db


def snr_db(rx_power_dbm: float, noise_floor: float) -> float:
    """Signal-to-noise ratio in dB for a received power and noise floor in dBm."""
    return rx_power_dbm - noise_floor
