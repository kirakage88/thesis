"""H2a and H2b with hyperparameter tuning (long): every fit tunes again on its own training units.

    python H2-long.py --set synthetic        same options as h2.py
"""
import h2
from tuning import LongRun

if __name__ == "__main__":
    h2.main(run_class=LongRun)
