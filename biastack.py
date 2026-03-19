"""
Biastack: computational implementation for behavioral economics analysis.

Biastack refers to the compounding effect when multiple cognitive biases operate simultaneously, amplifying deviations from rational choice beyond the additive impact of individual biases. The phenomenon describes systematic interactions where one bias reinforces another, creating multiplicative rather than additive effects on decision-making errors. This module provides a reproducible calculator that validates the canonical channels, normalizes each series, computes a weighted index, and supports simple counterfactual policy simulation. The design is intentionally transparent so researchers can inspect how the concept moves from definition to code. Typical uses include comparative diagnostics, notebook-based scenario testing, and integration into empirical pipelines where consistent measurement matters as much as prediction.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

# Biastack channels track the observable anatomy of the canonical definition.
TERM_CHANNELS = [
    "loss_aversion_intensity",  # Loss aversion intensity captures a distinct economic channel.
    "recency_bias_strength",  # Recency bias strength captures a distinct economic channel.
    "overconfidence_score",  # Overconfidence score captures a distinct economic channel.
    "anchoring_sensitivity",  # Anchoring sensitivity captures a distinct economic channel.
    "choice_complexity",  # Choice complexity captures a distinct economic channel.
    "cognitive_load",  # Cognitive load captures a distinct economic channel.
    "debiasing_support",  # Debiasing support mitigates exposure when it is high.
]

# Weighted channels preserve the repository's existing score logic.
WEIGHTED_CHANNELS = [
    "loss_aversion_intensity",
    "recency_bias_strength",
    "overconfidence_score",
    "anchoring_sensitivity",
    "choice_complexity",
    "cognitive_load",
    "debiasing_support",
]

# Default weights encode the relative economic importance of each weighted channel.
DEFAULT_WEIGHTS: dict[str, float] = {
    "loss_aversion_intensity": 0.18,  # Loss aversion intensity captures a distinct economic channel.
    "recency_bias_strength": 0.14,  # Recency bias strength captures a distinct economic channel.
    "overconfidence_score": 0.14,  # Overconfidence score captures a distinct economic channel.
    "anchoring_sensitivity": 0.14,  # Anchoring sensitivity captures a distinct economic channel.
    "choice_complexity": 0.12,  # Choice complexity captures a distinct economic channel.
    "cognitive_load": 0.12,  # Cognitive load captures a distinct economic channel.
    "debiasing_support": 0.16,  # Debiasing support mitigates exposure when it is high.
}


class BiastackCalculator:
    """
    Compute Biastack index scores from tabular data.

    Parameters
    ----------
    weights : dict[str, float] | None
        Optional weights overriding DEFAULT_WEIGHTS. Keys must match
        WEIGHTED_CHANNELS and values must sum to 1.0.
    """

    def __init__(self, weights: Optional[dict[str, float]] = None) -> None:
        # Alternative weights are useful for robustness checks across specifications.
        self.weights = weights or DEFAULT_WEIGHTS.copy()

        # Exact key matching prevents silent omission of economically relevant channels.
        if set(self.weights) != set(WEIGHTED_CHANNELS):
            raise ValueError(f"Weights must include exactly these channels: {WEIGHTED_CHANNELS}")

        # Unit-sum weights keep the index interpretable across datasets.
        if abs(sum(self.weights.values()) - 1.0) >= 1e-6:
            raise ValueError("Weights must sum to 1.0")

    @staticmethod
    def _normalise(series: pd.Series) -> pd.Series:
        """
        Return min-max normalized values on the unit interval.
        """
        lo = float(series.min())
        hi = float(series.max())
        if hi == lo:
            # Degenerate channels should not create spurious variation.
            return pd.Series(np.zeros(len(series)), index=series.index)
        return (series - lo) / (hi - lo)

    def calculate_biastack(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Compute normalized channels, composite scores, and qualitative bands.
        """
        # Full channel validation keeps the score tied to the canonical definition.
        missing = [channel for channel in TERM_CHANNELS if channel not in df.columns]
        if missing:
            raise ValueError(f"Missing Biastack channels: {missing}")

        out = df.copy()
        for channel in TERM_CHANNELS:
            out[f"{channel}_norm"] = self._normalise(out[channel])

        # Positive channels intensify the mechanism while negative channels offset it.
        out["biastack_index"] = (
            + self.weights["loss_aversion_intensity"] * out["loss_aversion_intensity_norm"]
            + self.weights["recency_bias_strength"] * out["recency_bias_strength_norm"]
            + self.weights["overconfidence_score"] * out["overconfidence_score_norm"]
            + self.weights["anchoring_sensitivity"] * out["anchoring_sensitivity_norm"]
            + self.weights["choice_complexity"] * out["choice_complexity_norm"]
            + self.weights["cognitive_load"] * out["cognitive_load_norm"]
            + self.weights["debiasing_support"] * (1.0 - out["debiasing_support_norm"])
        )

        # Three bands keep the metric usable in audits, papers, and dashboards.
        out["biastack_band"] = pd.cut(
            out["biastack_index"],
            bins=[-np.inf, 0.33, 0.66, np.inf],
            labels=["low", "moderate", "high"],
        )
        return out

    def simulate_policy(self, df: pd.DataFrame, channel: str, reduction: float = 0.2) -> pd.DataFrame:
        """
        Simulate a policy shock that reduces one observed channel.
        """
        if channel not in TERM_CHANNELS:
            raise ValueError(f"Unknown Biastack channel: {channel}")
        if reduction < 0.0 or reduction > 1.0:
            raise ValueError("reduction must be between 0.0 and 1.0")

        # Counterfactual shocks translate reforms into score movements.
        df_policy = df.copy()
        df_policy[channel] = df_policy[channel] * (1 - reduction)
        return self.calculate_biastack(df_policy)


if __name__ == "__main__":
    sample = pd.read_csv("biastack_dataset.csv")
    calc = BiastackCalculator()
    print(calc.calculate_biastack(sample)[["biastack_index", "biastack_band"]].head(10).to_string(index=False))

    scenario = calc.simulate_policy(sample, channel="loss_aversion_intensity", reduction=0.15)
    print("\nPolicy Scenario Mean Index:")
    print(float(scenario["biastack_index"].mean()))
