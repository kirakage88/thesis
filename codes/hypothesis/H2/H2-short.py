"""H2a and H2b with hyperparameter tuning (short): each model is tuned once on all healthy units.

    python H2-short.py --set synthetic        same options as h2.py
"""
import h2
from tuning import ShortRun

if __name__ == "__main__":
    h2.main(run_class=ShortRun)
