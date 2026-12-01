"""Summarise the JSON log lines the API writes (event "prediction" and "rejected").

    docker logs price-api | python monitor.py
    python monitor.py api.log --alert-rejected 0.2 --alert-p95-ms 500

Standard library only. Lines that are not JSON (for example uvicorn's access log) are ignored.
With an --alert option the exit code is 1 when the limit is exceeded, so a scheduler or CI job can fail on it.

This tells you how the service is behaving. It does not tell you whether the predictions are still
accurate: that needs real prices to compare against (see docs/DEPLOYMENT_GUIDES.md).
"""
import argparse
import json
import statistics
import sys
from collections import Counter


PREDICTION_FIELDS = {"price_eur": (int, float), "latency_ms": (int, float), "neighbourhood": str,
                     "studio": bool, "model_sha256": str}


def is_valid(event) -> bool:
    """A rejection needs nothing else; a prediction needs every field the summary reads, with the right type."""
    if not isinstance(event, dict) or event.get("event") not in {"prediction", "rejected"}:
        return False
    if event["event"] == "rejected":
        return True
    for key, kind in PREDICTION_FIELDS.items():
        value = event.get(key)
        if not isinstance(value, kind) or (isinstance(value, bool) and kind is not bool):  # True is an int too
            return False
    return True


def read_events(lines):
    """Yield the API's events. Lines that are not JSON, or not a complete event, are skipped."""
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if is_valid(event):
            yield event


def percentile(values, q):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))]


def summarise(events) -> dict:
    events = list(events)
    predictions = [e for e in events if e["event"] == "prediction"]
    rejected = [e for e in events if e["event"] == "rejected"]
    summary = {"predictions": len(predictions), "rejected": len(rejected),
               "rejected_share": round(len(rejected) / len(events), 3) if events else 0.0}
    if predictions:
        prices = [e["price_eur"] for e in predictions]
        latency = [e["latency_ms"] for e in predictions]
        summary.update(
            price_eur={"mean": round(statistics.mean(prices), 1), "min": min(prices), "max": max(prices)},
            latency_ms={"p50": percentile(latency, 0.5), "p95": percentile(latency, 0.95), "max": max(latency)},
            studio_share=round(sum(bool(e["studio"]) for e in predictions) / len(predictions), 3),
            by_neighbourhood=dict(Counter(e["neighbourhood"] for e in predictions).most_common()),
            model_versions=sorted({e["model_sha256"] for e in predictions}))
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", nargs="?", help="log file (default: read standard input)")
    parser.add_argument("--alert-rejected", type=float, metavar="SHARE",
                        help="fail if more than this share of requests is rejected")
    parser.add_argument("--alert-p95-ms", type=float, metavar="MS",
                        help="fail if the 95th percentile latency is above this")
    args = parser.parse_args(argv)
    if args.log:
        with open(args.log, encoding="utf-8", errors="replace") as handle:
            summary = summarise(read_events(handle))
    else:
        summary = summarise(read_events(sys.stdin))
    print(json.dumps(summary, indent=2))
    alerts = []
    if args.alert_rejected is not None and summary["rejected_share"] > args.alert_rejected:
        alerts.append(f"rejected share {summary['rejected_share']} is above {args.alert_rejected}")
    if args.alert_p95_ms is not None and summary.get("latency_ms", {}).get("p95", 0) > args.alert_p95_ms:
        alerts.append(f"p95 latency {summary['latency_ms']['p95']} ms is above {args.alert_p95_ms}")
    for alert in alerts:
        print(f"ALERT: {alert}", file=sys.stderr)
    return 1 if alerts else 0


if __name__ == "__main__":
    sys.exit(main())
