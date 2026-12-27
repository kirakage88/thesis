"""PMV of one or many windows (ISO 7730), with the constants of Hypothesis 3."""
import numpy as np
from pythermalcomfort.models import pmv_ppd_iso

MET, CLO, WORK = 1.1, 0.7, 0.0
CONSTANT_SPEED = 0.1


def pmv(ta, rh, speed, met=MET, clo=CLO):
    """Air temperature (deg C), relative humidity (%), room air speed (m/s).
    Mean radiant temperature = air temperature. Nothing is blanked or cut off outside the limits."""
    ta, rh, speed = (np.asarray(v, float) for v in np.broadcast_arrays(ta, rh, speed))
    return np.asarray(pmv_ppd_iso(tdb=ta, tr=ta, vr=speed, rh=rh, met=met, clo=clo, wme=WORK,
                                  limit_inputs=False, round_output=False).pmv, float)


def outside_limits(ta, rh, speed, value):
    """True where an input or the PMV is outside the applicability limits of ISO 7730."""
    ta, rh, speed, value = (np.asarray(v, float) for v in np.broadcast_arrays(ta, rh, speed, value))
    vapour = rh * 10.0 * np.exp(16.6536 - 4030.183 / (ta + 235.0))  # Pa
    return (ta < 10) | (ta > 30) | (speed < 0) | (speed > 1) | (vapour > 2700) | (np.abs(value) > 2)
