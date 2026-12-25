from pathlib import Path
import orjson

def render_html_single(report: dict, output: Path) -> Path:
    """Минимальная реализация single-file HTML — полный HTML в frontend."""
    html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8"/>
  <title>CRYPTOGRAND — {report['meta']['address']}</title>
  <style>
    body {{ font-family: system-ui; margin: 2rem; }}
    pre {{ background: #f5f5f5; padding: 1rem; overflow: auto; }}
  </style>
</head>
<body>
  <h1>CRYPTOGRAND</h1>
  <p>Адрес: <code>{report['meta']['address']}</code></p>
  <p>Сеть: {report['meta']['chain']} · Глубина: {report['meta']['depth']}</p>
  <pre id="data"></pre>
  <script id="report-data" type="application/json">{orjson.dumps(report).decode()}</script>
  <script>
    const DATA = JSON.parse(document.getElementById('report-data').textContent);
    document.getElementById('data').textContent = JSON.stringify(DATA.summary, null, 2);
  </script>
</body>
</html>"""
    output.write_text(html, encoding="utf-8")
    return output
