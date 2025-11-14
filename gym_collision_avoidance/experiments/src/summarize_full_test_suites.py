#!/usr/bin/env python3
"""Summarize full_test_suite stats pickles into a Markdown table."""
import argparse
import math
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    default_dir = Path(__file__).resolve().parents[1] / 'results' / 'full_test_suites'
    parser.add_argument(
        '--results-dir',
        type=Path,
        default=default_dir,
        help='Directory containing <num>_agents/stats folders (default: %(default)s)',
    )
    return parser.parse_args()


def load_pickles(stats_dir: Path) -> pd.DataFrame:
    frames: List[pd.DataFrame] = []
    for pickle_path in sorted(stats_dir.glob('stats_*.p')):
        try:
            frames.append(pd.read_pickle(pickle_path))
        except Exception as exc:  # pragma: no cover
            print(f"Warning: failed to read {pickle_path}: {exc}")
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def compute_extra_time(stats: pd.Series) -> pd.Series:
    if stats.empty:
        return pd.Series(dtype=float)
    return stats.apply(lambda arr: float(np.mean(np.asarray(arr, dtype=float))))


def summarize_dir(stats_dir: Path) -> dict:
    df = load_pickles(stats_dir)
    if df.empty:
        return {}
    num_agents = stats_dir.parent.name.split('_')[0]
    episodes = len(df)
    collision_rate = df['collision'].astype(float).mean() * 100.0
    stuck_rate = df['any_stuck'].astype(float).mean() * 100.0
    failure_rate = ((df['collision'].astype(float) + df['any_stuck'].astype(float)) > 0).mean() * 100.0

    success = df[df['all_at_goal'].astype(float) == 1.0]
    extra_stats = compute_extra_time(success['extra_time_to_goal'])
    if extra_stats.empty:
        avg = p75 = p90 = math.nan
    else:
        avg = extra_stats.mean()
        p75 = np.percentile(extra_stats, 75)
        p90 = np.percentile(extra_stats, 90)

    return {
        'num_agents': int(num_agents),
        'episodes': episodes,
        'failure_rate': failure_rate,
        'collision_rate': collision_rate,
        'stuck_rate': stuck_rate,
        'extra_avg': avg,
        'extra_p75': p75,
        'extra_p90': p90,
    }


def format_float(value: float, decimals: int) -> str:
    if math.isnan(value):
        return 'N/A'
    return f"{value:.{decimals}f}"


def main() -> None:
    args = parse_args()
    rows = []
    for stats_dir in sorted(args.results_dir.glob('*_agents/stats')):
        summary = summarize_dir(stats_dir)
        if summary:
            rows.append(summary)
    if not rows:
        print('No stats pickles found.')
        return

    headers = ['Agents', 'Episodes', 'Failure %', 'Collision %', 'Stuck %', 'Extra Avg (s)', 'Extra 75th (s)', 'Extra 90th (s)']
    print('| ' + ' | '.join(headers) + ' |')
    print('| ' + ' | '.join(['---'] * len(headers)) + ' |')
    for row in sorted(rows, key=lambda r: r['num_agents']):
        print(
            '| {num_agents} | {episodes} | {fail:.2f} | {coll:.2f} | {stuck:.2f} | {avg} | {p75} | {p90} |'.format(
                num_agents=row['num_agents'],
                episodes=row['episodes'],
                fail=row['failure_rate'],
                coll=row['collision_rate'],
                stuck=row['stuck_rate'],
                avg=format_float(row['extra_avg'], 3),
                p75=format_float(row['extra_p75'], 3),
                p90=format_float(row['extra_p90'], 3),
            )
        )


if __name__ == '__main__':
    main()
