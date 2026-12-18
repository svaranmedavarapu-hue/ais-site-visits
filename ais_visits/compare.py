"""Compare AIS trip counts with the Army Corps disposal log, and redraw the figure.

    python -m ais_visits.compare
"""

import csv
from datetime import date


def load_days(path="data/daily_counts.csv"):
    with open(path) as f:
        return [
            {
                "day": date.fromisoformat(row["day"]),
                "covered": row["receiver_up_all_day"] == "True",
                "logged": int(row["logged_loads"]),
                "ais": int(row["ais_trips"]),
            }
            for row in csv.DictReader(f)
        ]


def score(days):
    """Recall and mean absolute error, on days when the receiver worked all 24 hours."""
    days = [d for d in days if d["covered"]]
    logged = sum(d["logged"] for d in days)
    matched = sum(min(d["logged"], d["ais"]) for d in days)
    error = sum(abs(d["logged"] - d["ais"]) for d in days)
    return {
        "days": len(days),
        "logged": logged,
        "matched": matched,
        "recall": matched / logged,
        "mean_abs_error": error / len(days),
    }


def plot(days, output):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 3.8))
    for d in days:
        if not d["covered"]:
            noon = d["day"].toordinal()
            ax.axvspan(noon - 0.5, noon + 0.5, color="0.92", lw=0)
    x = [d["day"].toordinal() for d in days]
    ax.bar(x, [d["logged"] for d in days], color="#86b6ef", label="loads in the official log")
    ax.plot(x, [d["ais"] for d in days], "o", ms=3.5, color="#0b0b0b", label="trips found in AIS")
    months = [d["day"] for d in days if d["day"].day == 1]
    ax.set_xticks([m.toordinal() for m in months], [f"{m:%b %Y}" for m in months])
    ax.set_xlim(x[0] - 1, x[-1] + 1)
    ax.set_ylim(0, 6)
    ax.set_ylabel("Per day")
    ax.set_title("Grey: AIS receiver down for part of the day, not scored", fontsize=10)
    ax.legend(frameon=False, loc="upper left", ncols=2)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(output, dpi=150)


def main():
    days = load_days()
    result = score(days)
    print(f"{result['days']} scored days, {result['logged']} logged loads")
    print(f"recall {result['recall']:.1%}, mean error {result['mean_abs_error']:.2f} trips per day")
    plot(days, "data/daily_counts.png")


if __name__ == "__main__":
    main()
