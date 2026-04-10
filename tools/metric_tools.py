"""Metric analysis tools for the War Room system."""

import json
import statistics
import os


def aggregate_metrics(metrics_data):
    """Aggregate metrics across all days and determine trends.
    
    Returns a summary dict with average, min, max, and trend for each metric.
    """
    days = metrics_data["days"]
    metric_names = [
        "activation_conversion", "dau_wau_ratio", "d1_retention",
        "crash_rate", "api_latency_p95", "payment_success_rate",
        "support_ticket_volume", "feature_adoption_funnel"
    ]
    
    summary = {}
    for metric in metric_names:
        values = [day[metric] for day in days]
        
        min_val = min(values)
        max_val = max(values)
        min_day = values.index(min_val) + 1
        max_day = values.index(max_val) + 1
        avg_val = statistics.mean(values)
        
        # Trend: compare average of last 3 days vs first 3 days
        first_3_avg = statistics.mean(values[:3])
        last_3_avg = statistics.mean(values[-3:])
        
        # For metrics where higher is worse (crash_rate, api_latency, support_tickets)
        inverse_metrics = {"crash_rate", "api_latency_p95", "support_ticket_volume"}
        
        diff = last_3_avg - first_3_avg
        threshold = 0.05 * first_3_avg if first_3_avg != 0 else 0.01
        
        if metric in inverse_metrics:
            if diff > threshold:
                trend = "degrading"
            elif diff < -threshold:
                trend = "improving"
            else:
                trend = "stable"
        else:
            if diff > threshold:
                trend = "improving"
            elif diff < -threshold:
                trend = "degrading"
            else:
                trend = "stable"
        
        summary[metric] = {
            "average": round(avg_val, 4),
            "min": {"value": round(min_val, 4), "day": min_day},
            "max": {"value": round(max_val, 4), "day": max_day},
            "trend": trend
        }
    
    return summary


def detect_anomalies(metrics_data):
    """Detect anomalous metric values using statistical analysis.
    
    Flags days where a metric deviates more than 1.5 standard deviations from the mean.
    Returns a list of anomaly dicts with severity ratings.
    """
    days = metrics_data["days"]
    metric_names = [
        "activation_conversion", "dau_wau_ratio", "d1_retention",
        "crash_rate", "api_latency_p95", "payment_success_rate",
        "support_ticket_volume", "feature_adoption_funnel"
    ]
    
    anomalies = []
    for metric in metric_names:
        values = [day[metric] for day in days]
        mean_val = statistics.mean(values)
        
        if len(values) > 1:
            std_val = statistics.stdev(values)
        else:
            std_val = 0
        
        if std_val == 0:
            continue
        
        for i, val in enumerate(values):
            deviation = abs(val - mean_val) / std_val
            if deviation > 1.5:
                severity = "HIGH" if deviation > 2.0 else "MEDIUM"
                anomalies.append({
                    "metric": metric,
                    "day": i + 1,
                    "actual_value": round(val, 4),
                    "expected_range": {
                        "low": round(mean_val - 1.5 * std_val, 4),
                        "high": round(mean_val + 1.5 * std_val, 4)
                    },
                    "deviation_std": round(deviation, 2),
                    "severity": severity
                })
    
    return anomalies


if __name__ == "__main__":
    data_path = os.path.join(os.path.dirname(__file__), "..", "data", "metrics.json")
    with open(data_path) as f:
        metrics_data = json.load(f)
    
    print("=" * 60)
    print("METRIC AGGREGATION RESULTS")
    print("=" * 60)
    summary = aggregate_metrics(metrics_data)
    for metric, info in summary.items():
        print(f"\n{metric}:")
        print(f"  Average: {info['average']}")
        print(f"  Min: {info['min']['value']} (Day {info['min']['day']})")
        print(f"  Max: {info['max']['value']} (Day {info['max']['day']})")
        print(f"  Trend: {info['trend']}")
    
    print("\n" + "=" * 60)
    print("ANOMALY DETECTION RESULTS")
    print("=" * 60)
    anomalies = detect_anomalies(metrics_data)
    if anomalies:
        for a in anomalies:
            print(f"\n[{a['severity']}] {a['metric']} on Day {a['day']}")
            print(f"  Actual: {a['actual_value']}")
            print(f"  Expected range: {a['expected_range']['low']} - {a['expected_range']['high']}")
    else:
        print("No anomalies detected.")
    
    print(f"\nTotal anomalies: {len(anomalies)}")
