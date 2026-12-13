"""Casino gold/08: the generator's actual_win_loss is player-side, so house win is its negation."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "notebooks" / "gold" / "08_gold_player_table_daily.py"
GEN = ROOT / "data_generation" / "generators" / "table_games_generator.py"


def test_generator_convention_is_player_side() -> None:
    # Negative on average (player loses); the sign flip in the notebook depends on this range.
    assert "rng.uniform(-0.5, 0.3)" in GEN.read_text(encoding="utf-8")


def test_house_win_negates_player_side_actual_win_loss() -> None:
    text = GOLD.read_text(encoding="utf-8")
    assert '(-sum("actual_win_loss")).alias("total_house_win")' in text
    assert '.withColumn("player_net_win", -col("total_house_win"))' in text
