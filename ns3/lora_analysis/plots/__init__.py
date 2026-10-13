"""
Plotting functions for all scenarios.
"""

from .heatmaps import (
    plot_der_heatmap,
    plot_rssi_heatmap,
    plot_snr_heatmap,
    plot_collision_heatmap,
    plot_dominance_heatmap,
)

from .lineplots import (
    plot_der_vs_distance,
    plot_rssi_vs_distance,
    plot_snr_vs_distance,
    plot_metrics_vs_distance,
)

from .comparison import (
    plot_scenario_comparison,
    plot_sf_comparison,
    plot_model_comparison,
)

from .distributions import (
    plot_rssi_distribution,
    plot_snr_distribution,
    plot_der_distribution,
)

__all__ = [
    # Heatmaps
    "plot_der_heatmap",
    "plot_rssi_heatmap",
    "plot_snr_heatmap",
    "plot_collision_heatmap",
    "plot_dominance_heatmap",
    # Line plots
    "plot_der_vs_distance",
    "plot_rssi_vs_distance",
    "plot_snr_vs_distance",
    "plot_metrics_vs_distance",
    # Comparison
    "plot_scenario_comparison",
    "plot_sf_comparison",
    "plot_model_comparison",
    # Distributions
    "plot_rssi_distribution",
    "plot_snr_distribution",
    "plot_der_distribution",
]


# ---------------------------------------------------------------------------
# Paper output mode
# ---------------------------------------------------------------------------
from contextlib import contextmanager as _contextmanager
from . import distributions as _dist


@_contextmanager
def paper_style(width_in: float = 3.5, height_in: float = 2.6,
                font_pt: float = 8.0, glossary: bool = False):
    """Draw the same figures at paper size instead of screen size.

    The default screen figure is 12 in wide with 12 pt axis labels; dropped into
    an 8.89 cm journal column that becomes 3.5 pt.  Inside this context the
    figures are drawn at `width_in` with type scaled so the axis labels land at
    roughly `font_pt`, which keeps them legible at 100 % scale.

        with paper_style():
            plot_outcome_distribution(df, out)
    """
    prev = (_dist.FIGSIZE, _dist.FONT_SCALE, _dist.SHOW_GLOSSARY)
    _dist.FIGSIZE = (width_in, height_in)
    _dist.FONT_SCALE = font_pt / 12.0
    _dist.SHOW_GLOSSARY = glossary
    try:
        yield
    finally:
        _dist.FIGSIZE, _dist.FONT_SCALE, _dist.SHOW_GLOSSARY = prev


try:
    __all__.append("paper_style")
except NameError:
    pass
