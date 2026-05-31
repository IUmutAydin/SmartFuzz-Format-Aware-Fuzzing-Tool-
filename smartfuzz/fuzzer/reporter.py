import os
from jinja2 import Template

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>SmartFuzz Report</title>
<style>
body{font-family:Consolas,monospace;background:#1a1a2e;color:#eee;padding:20px}
h1{color:#e94560;border-bottom:2px solid #e94560}
.stats{display:flex;gap:20px;margin:20px 0}
.stat-box{background:#16213e;padding:15px 25px;border-radius:8px;text-align:center}
.stat-box .num{font-size:2em;font-weight:bold;color:#e94560}
.stat-box .label{font-size:0.8em;color:#aaa}
table{width:100%;border-collapse:collapse;margin-top:20px}
th{background:#0f3460;padding:10px;text-align:left}
td{padding:10px;border-bottom:1px solid #333}
.CRITICAL{color:#ff4444;font-weight:bold}
.MEDIUM{color:#ffaa00}
.LOW{color:#44aaff}
pre{background:#0f3460;padding:10px;overflow-x:auto;border-radius:4px;max-height:150px}
</style>
</head>
<body>
<h1>SmartFuzz - Fuzzing Report</h1>
<div class="stats">
  <div class="stat-box"><div class="num">{{ total_runs }}</div><div class="label">Total Inputs</div></div>
  <div class="stat-box"><div class="num">{{ crashes|length }}</div><div class="label">Crashes</div></div>
  <div class="stat-box"><div class="num">{{ elapsed }}</div><div class="label">Seconds</div></div>
  <div class="stat-box"><div class="num">{{ unique_signals }}</div><div class="label">Unique Signals</div></div>
</div>
<h2>Crash Details</h2>
<table>
<tr><th>#</th><th>Severity</th><th>Signal</th><th>Return Code</th><th>Input Size</th><th>Testcase</th></tr>
{% for c in crashes %}
<tr>
  <td>{{ loop.index }}</td>
  <td class="{{ c.severity }}">{{ c.severity }}</td>
  <td>{{ c.signal }}</td>
  <td>{{ c.returncode }}</td>
  <td>{{ c.input_size }} bytes</td>
  <td>{{ c.testcase_path }}</td>
</tr>
{% endfor %}
</table>
{% if crashes %}
<h2>Stderr Previews</h2>
{% for c in crashes %}
<h3>Crash {{ loop.index }} ({{ c.signal }})</h3>
<pre>{{ c.stderr_preview }}</pre>
{% endfor %}
{% endif %}
</body>
</html>"""


def generate_report(runner, elapsed: float, output_path: str = "report.html"):
    crashes = [c.to_dict() for c in runner.crashes]
    unique_signals = len(set(c["signal"] for c in crashes)) if crashes else 0

    html = Template(HTML_TEMPLATE).render(
        total_runs=runner.total_runs,
        crashes=crashes,
        elapsed=f"{elapsed:.1f}",
        unique_signals=unique_signals,
    )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    return output_path
