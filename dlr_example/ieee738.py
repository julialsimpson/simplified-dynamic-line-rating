"""
ieee738.py — steady-state thermal rating of a bare overhead conductor (IEEE Std 738-2023).

Created: 2026-12-11
Goal:
    Compute the ampacity of a span from air temperature, wind speed, and the
    angle between the wind and the conductor. A trimmed copy of the research
    repository's ieee738_2023.py: steady state only, with the standard's own
    solar-position model or a measured irradiance.

Inputs:  Conductor (defaults: 795 kcmil 26/7 Drake ACSR), Weather, solar gain.
Outputs: ampacity [A].

Decisions and assumptions:
    # DECISION: emissivity = absorptivity = 0.8, the values of the standard's
    #   worked example (Sec. 4.6.1.1), so the test reproduces its 1025 A.
    # DECISION: K_angle multiplies forced convection linearly (Eqs. 9-10), and
    #   the wind angle is folded to [0, 90] degrees (Eq. 19's valid domain).
    # DECISION: air density includes the film-temperature correction (Eq. 15).
    # ASSUMPTION: radial temperature gradient neglected, T_avg = T_s (Sec. 4.5.2).
    # LIMITATION: steady state only; no transient rating, no magnetic-core effect.

References:
    IEEE Std 738-2023, IEEE Standard for Calculating the Current-Temperature
    Relationship of Bare Overhead Conductors.
    https://ieeexplore.ieee.org/stamp/stamp.jsp?tp=&arnumber=10382442

Modifications: (none)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class Conductor:
    name: str = "Drake 795 kcmil 26/7 ACSR"
    diameter_m: float = 0.02814
    R_low_ohm_per_m: float = 7.283e-5      # at 25 C
    R_high_ohm_per_m: float = 8.688e-5     # at 75 C
    T_low_C: float = 25.0
    T_high_C: float = 75.0
    emissivity: float = 0.8
    absorptivity: float = 0.8
    T_max_C: float = 95.0                  # maximum operating temperature used in the paper

    def R(self, T_C):
        slope = (self.R_high_ohm_per_m - self.R_low_ohm_per_m) / (self.T_high_C - self.T_low_C)
        return slope * (np.asarray(T_C, float) - self.T_low_C) + self.R_low_ohm_per_m   # Eq. 33


def k_angle(phi_deg):
    """Wind-direction factor, Eq. 19. phi = angle between wind and conductor axis."""
    phi = np.abs(np.asarray(phi_deg, float)) % 180.0
    phi = np.where(phi > 90.0, 180.0 - phi, phi)
    p = np.radians(phi)
    return 1.194 - np.cos(p) + 0.194 * np.cos(2 * p) + 0.368 * np.sin(2 * p)


def wind_conductor_angle(wind_from_deg, conductor_bearing_deg):
    """Angle in [0, 90] between a wind (meteorological 'from' direction) and a conductor axis."""
    d = np.abs((np.asarray(wind_from_deg, float) - np.asarray(conductor_bearing_deg, float)) % 180.0)
    return np.where(d > 90.0, 180.0 - d, d)


def _air(T_film, elevation_m=0.0):
    rho = (1.293 - 1.525e-4 * elevation_m + 6.379e-9 * elevation_m**2) / (1 + 0.00367 * T_film)  # Eq. 15
    mu = 1.458e-6 * (T_film + 273.0) ** 1.5 / (T_film + 383.4)                                   # Eq. 13
    k = 2.424e-2 + 7.477e-5 * T_film - 4.407e-9 * T_film**2                                      # Eq. 17
    return rho, mu, k


def convective_loss(T_s, T_a, wind_ms, phi_deg, c: Conductor, elevation_m=0.0):
    """q_c = max(natural, forced low-Re, forced high-Re), Eqs. 6-10 [W/m]."""
    T_a, wind_ms = np.asarray(T_a, float), np.asarray(wind_ms, float)
    dT = T_s - T_a
    rho, mu, k = _air((T_s + T_a) / 2.0, elevation_m)
    q_cn = 3.645 * np.sqrt(rho) * c.diameter_m**0.75 * np.maximum(dT, 0) ** 1.25
    Re = np.maximum(c.diameter_m * rho * wind_ms / mu, 1e-9)
    K = k_angle(phi_deg)
    forced = np.maximum(K * (1.01 + 1.35 * Re**0.52) * k * dT, K * 0.754 * Re**0.6 * k * dT)
    forced = np.where(wind_ms <= 0, 0.0, forced)
    return np.maximum(q_cn, forced)


def radiative_loss(T_s, T_a, c: Conductor):
    """q_r, Eq. 21 [W/m]."""
    T_a = np.asarray(T_a, float)
    return 17.8 * c.diameter_m * c.emissivity * (((T_s + 273) / 100) ** 4 - ((T_a + 273) / 100) ** 4)


def solar_gain_measured(irradiance_W_m2, c: Conductor):
    """q_s = alpha * Q_se * D, with rays taken normal to the conductor (conservative)."""
    return c.absorptivity * np.asarray(irradiance_W_m2, float) * c.diameter_m


def solar_gain_position(c: Conductor, lat_deg, day_of_year, hour_solar, line_azimuth_deg, elevation_m=0.0):
    """q_s from the standard's solar-position model, clear atmosphere (Eqs. 23-32)."""
    decl = 23.45 * math.sin(math.radians((284 + day_of_year) / 365 * 360))
    omega = (hour_solar - 12) * 15
    lat, d, w = map(math.radians, (lat_deg, decl, omega))
    Hc = math.degrees(math.asin(math.cos(lat) * math.cos(d) * math.cos(w) + math.sin(lat) * math.sin(d)))
    if Hc <= 0:
        return 0.0
    chi = math.sin(w) / (math.sin(lat) * math.cos(w) - math.cos(lat) * math.tan(d))
    C = (0.0 if chi >= 0 else 180.0) if omega < 0 else (180.0 if chi >= 0 else 360.0)
    Zc = C + math.degrees(math.atan(chi))
    coeffs = (-42.2391, 63.8044, -1.9220, 3.46921e-2, -3.61118e-4, 1.94318e-6, -4.07608e-9)
    Qs = max(sum(a * Hc**i for i, a in enumerate(coeffs)), 0.0)
    Qse = (1 + 1.148e-4 * elevation_m - 1.108e-8 * elevation_m**2) * Qs
    theta = math.acos(math.cos(math.radians(Hc)) * math.cos(math.radians(Zc - line_azimuth_deg)))
    return max(c.absorptivity * Qse * math.sin(theta) * c.diameter_m, 0.0)


def ampacity(T_a, wind_ms, phi_deg, q_solar, c: Conductor | None = None, elevation_m=0.0):
    """I = sqrt((q_c + q_r - q_s) / R(T_max)), Eq. 2 [A]. Vectorized over weather."""
    c = c or Conductor()
    T = c.T_max_C
    q = convective_loss(T, T_a, wind_ms, phi_deg, c, elevation_m) + radiative_loss(T, T_a, c) - q_solar
    return np.sqrt(np.where(q > 0, q, np.nan) / c.R(T))
