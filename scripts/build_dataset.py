"""Build data/modeling_dataset.csv from the downloads in data/raw/, check it, and cut the sample."""

from __future__ import annotations

from src import config as cfg
from src import data


def main() -> None:
    df = data.build()
    missing = df.isna().sum()
    print(f"{len(df):,} hours, {df.index.min():%Y-%m-%d %H:%M} to {df.index.max():%Y-%m-%d %H:%M} UTC")
    print("Missing values:", "none" if not missing.any() else missing[missing > 0].to_dict())
    for path in (data.write(df), data.write_sample(df)):
        print(f"Wrote {path.relative_to(cfg.ROOT)} ({path.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
