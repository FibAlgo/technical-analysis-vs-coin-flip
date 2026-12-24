#!/usr/bin/env bash
# Every check in this repository. They load nothing. The last one needs numpy and scipy.
set -e
cd "$(dirname "$0")/.."
python indicator_count.py test
python candle_count.py selftest
python chart_pattern_count.py selftest
python streak_study.py mode=selftest
python volatility_clusters.py test=true
python rsi_settings_count.py test < /dev/null
python tests/test_your_rule.py
python tests/test_ai_seen_vs_new.py
