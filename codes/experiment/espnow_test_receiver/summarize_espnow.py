"""Summarise a capture from capture_espnow.ps1 into the numbers for the record sheets.

Usage: python summarize_espnow.py <capture.csv> [<capture2.csv> ...]
Reads the D (data), E (echo) and A (start acknowledgement) lines.
"""
import csv
import statistics as stats
import sys
from collections import defaultdict


def summarise(path):
    data = defaultdict(list)    # node -> [(seq, rssi, arrival_us, length)]
    echoes = defaultdict(list)  # node -> [(seq, rssi, rtt_us)]
    acks = defaultdict(list)    # trial -> [(node, arrival_us)]
    queue = []                  # (high-water mark, dropped) reported by the receiver
    with open(path, newline="") as f:
        for row in csv.reader(f):
            if not row or row[0].startswith("#"):
                continue
            try:
                if row[0] == "D":
                    data[int(row[1])].append((int(row[3]), int(row[5]), int(row[4]), int(row[6])))
                elif row[0] == "Q":
                    queue.append((int(row[2]), int(row[3])))
                elif row[0] == "E":
                    echoes[int(row[1])].append((int(row[2]), int(row[4]), int(row[5])))
                elif row[0] == "A":
                    acks[int(row[2])].append((int(row[1]), int(row[3])))
            except (ValueError, IndexError):
                continue

    print(f"\n== {path}")
    if data:
        print("Data packets per node")
        print("node  sent  received  missing  dup  ooo  rssi_mean  rssi_min  rssi_max  bytes  pkt_per_s")
        for n in sorted(data):
            seqs = [d[0] for d in data[n]]
            r = [d[1] for d in data[n]]
            span = ((data[n][-1][2] - data[n][0][2]) % 2**32) / 1e6  # receiver clock, seconds
            rate = (len(data[n]) - 1) / span if span > 0 else 0
            size = max(d[3] for d in data[n])
            uniq = sorted(set(seqs))
            sent = uniq[-1] - uniq[0] + 1  # from the first to the last sequence number seen
            missing = sent - len(uniq)
            dup = len(seqs) - len(uniq)
            ooo = sum(1 for a, b in zip(seqs, seqs[1:]) if b < a)  # arrived after a later packet
            print(f"{n:>4} {sent:>5} {len(uniq):>9} {missing:>8} {dup:>4} {ooo:>4} {stats.mean(r):>10.1f} {min(r):>9} {max(r):>9} {size:>6} {rate:>10.2f}")
        print("(sent = last seq - first seq + 1; packets lost before the first or after the last one seen cannot be counted)")
    if echoes:
        print("Echoes of numbered commands (T1b)")
        print("node  echoes_received  highest_seq  rtt_mean_ms  rtt_max_ms  rssi_mean")
        for n in sorted(echoes):
            seqs = {s for s, _, _ in echoes[n]}
            rtt = [t / 1000 for _, _, t in echoes[n]]
            r = [x for _, x, _ in echoes[n]]
            print(f"{n:>4} {len(seqs):>16} {max(seqs) + 1:>12} {stats.mean(rtt):>12.2f} {max(rtt):>11.2f} {stats.mean(r):>10.1f}")
        print("(commands lost on the way to the node or the echo back = highest_seq - echoes_received)")
    if acks:
        print("START acknowledgement spread (T4b)")
        for t in sorted(acks):
            arr = [a for _, a in acks[t]]
            spread = (max(arr) - min(arr)) / 1000
            print(f"trial {t}: {len(arr)} nodes answered, spread {spread:.2f} ms")
    if queue:
        high, dropped = queue[-1]
        print(f"Receiver queue: high-water {high} of 64, dropped {dropped}")
    if not (data or echoes or acks):
        print("no D, E or A lines found")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    for p in sys.argv[1:]:
        summarise(p)
