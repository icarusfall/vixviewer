import os
from flask import Flask, jsonify, render_template_string
import yfinance as yf
from datetime import datetime

app = Flask(__name__)

TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VIX Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #fff;
            color: #111;
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 3rem 1rem;
        }
        .label {
            font-size: 1.1rem;
            color: #666;
            letter-spacing: 0.05em;
            margin-bottom: 0.5rem;
        }
        .vix-number {
            font-size: 6rem;
            font-weight: 700;
            line-height: 1;
        }
        .timestamp {
            font-size: 0.95rem;
            color: #999;
            margin-top: 0.5rem;
            margin-bottom: 2.5rem;
        }
        .chart-container {
            width: 100%;
            max-width: 800px;
        }
        .error {
            color: #c00;
            margin-top: 1rem;
        }
    </style>
</head>
<body>
    <div class="label">VIX &mdash; CBOE Volatility Index</div>
    <div class="vix-number" id="vix-value">--</div>
    <div class="timestamp" id="vix-timestamp"></div>
    <div class="chart-container">
        <canvas id="vix-chart"></canvas>
    </div>
    <div class="error" id="error"></div>

    <script>
        fetch('/api/vix')
            .then(r => r.json())
            .then(data => {
                if (data.error) {
                    document.getElementById('error').textContent = data.error;
                    return;
                }
                document.getElementById('vix-value').textContent = data.latest.toFixed(2);
                document.getElementById('vix-timestamp').textContent = 'As of ' + data.timestamp;

                const ctx = document.getElementById('vix-chart').getContext('2d');
                new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: data.history.map(d => d.date),
                        datasets: [{
                            label: 'VIX Close',
                            data: data.history.map(d => d.close),
                            borderColor: '#111',
                            borderWidth: 2,
                            pointRadius: 3,
                            pointBackgroundColor: '#111',
                            tension: 0.15,
                            fill: false
                        }]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: { display: false }
                        },
                        scales: {
                            x: {
                                ticks: { maxTicksLimit: 10, color: '#999' },
                                grid: { display: false }
                            },
                            y: {
                                ticks: { color: '#999' },
                                grid: { color: '#eee' }
                            }
                        }
                    }
                });
            })
            .catch(err => {
                document.getElementById('error').textContent = 'Failed to load VIX data.';
                console.error(err);
            });
    </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(TEMPLATE)


@app.route("/api/vix")
def api_vix():
    try:
        ticker = yf.Ticker("^VIX")

        # 30-day history
        hist = ticker.history(period="1mo")
        history = [
            {"date": d.strftime("%Y-%m-%d"), "close": round(row["Close"], 2)}
            for d, row in hist.iterrows()
        ]

        # Latest price — use the most recent close from history,
        # or fast_info for a more current reading if available
        try:
            latest = ticker.fast_info["lastPrice"]
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        except Exception:
            latest = hist["Close"].iloc[-1] if len(hist) > 0 else None
            timestamp = hist.index[-1].strftime("%Y-%m-%d") if len(hist) > 0 else "N/A"

        if latest is None:
            return jsonify({"error": "No VIX data available"}), 500

        return jsonify({
            "latest": round(float(latest), 2),
            "timestamp": timestamp,
            "history": history,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
