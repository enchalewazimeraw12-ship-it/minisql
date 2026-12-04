#!/usr/bin/env python3
"""Local browser interface for MiniSQL."""
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Timer
from urllib.parse import parse_qs
import webbrowser

from minisql.compiler import compile_source, load_catalog
from minisql.errors import CompilerError
from minisql.executor import execute


ROOT = Path(__file__).resolve().parent
DEFAULT_QUERY = "SELECT name, salary FROM employees WHERE id >= 9 ORDER BY id;"
URL = "http://127.0.0.1:8000"


def display_value(value):
    if value is None:
        return "NULL"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def render_results(source, catalog):
    if not source.strip():
        return '<p class="message">Enter a SELECT query above.</p>'

    result = compile_source(source, catalog)
    if result.errors:
        errors = "".join(f"<li>{escape(str(error))}</li>" for error in result.errors)
        return f'<section class="errors"><h2>Query errors</h2><ul>{errors}</ul></section>'
    if not result.plans:
        return '<p class="message">No query to run.</p>'

    sections = []
    try:
        for index, plan in enumerate(result.plans, start=1):
            header, rows = execute(plan, catalog)
            headings = "".join(f"<th>{escape(str(name))}</th>" for name in header)
            body = "".join(
                "<tr>" + "".join(
                    f"<td>{escape(display_value(value))}</td>" for value in row
                ) + "</tr>"
                for row in rows
            )
            sections.append(
                f"<section><h2>Result {index}</h2><div class=\"table-wrap\">"
                f"<table><thead><tr>{headings}</tr></thead>"
                f"<tbody>{body}</tbody></table></div>"
                f'<p class="count">{len(rows)} row(s)</p></section>'
            )
    except CompilerError as error:
        return f'<section class="errors"><h2>Execution error</h2><p>{escape(str(error))}</p></section>'
    return "".join(sections)


def render_page(query, results=""):
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MiniSQL Browser</title>
  <style>
    body {{ font: 16px system-ui, sans-serif; max-width: 960px; margin: 40px auto; padding: 0 20px; color: #172033; }}
    textarea {{ box-sizing: border-box; width: 100%; min-height: 120px; padding: 12px; font: 15px ui-monospace, monospace; }}
    button {{ margin-top: 10px; padding: 9px 18px; cursor: pointer; }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ border-collapse: collapse; min-width: 50%; }}
    th, td {{ border: 1px solid #cbd2dc; padding: 8px 12px; text-align: left; }}
    th {{ background: #edf2f8; }}
    .count, .message {{ color: #536174; }}
    .errors {{ color: #9b1c1c; }}
  </style>
</head>
<body>
  <h1>MiniSQL</h1>
  <p>Enter a query to run against the sample database.</p>
  <form method="post">
    <label for="query">SQL query</label>
    <textarea id="query" name="query" required>{escape(query)}</textarea>
    <br><button type="submit">Run query</button>
  </form>
  <main>{results}</main>
</body>
</html>"""


class MiniSQLHandler(BaseHTTPRequestHandler):
    catalog = None

    def _send_html(self, content):
        body = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        results = render_results(DEFAULT_QUERY, self.catalog)
        self._send_html(render_page(DEFAULT_QUERY, results))

    def do_POST(self):
        if self.path != "/":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        form = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True)
        query = form.get("query", [""])[0]
        results = render_results(query, self.catalog)
        self._send_html(render_page(query, results))


def main():
    MiniSQLHandler.catalog = load_catalog(str(ROOT / "data" / "sample_db.json"))
    server = HTTPServer(("127.0.0.1", 8000), MiniSQLHandler)
    print(f"MiniSQL is running at {URL} (press Ctrl+C to stop)")
    def open_browser():
        if not webbrowser.open(URL):
            print(f"Could not open a browser automatically. Visit {URL}")

    browser_timer = Timer(1, open_browser)
    browser_timer.daemon = True
    browser_timer.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nMiniSQL server stopped.")
    finally:
        browser_timer.cancel()
        server.server_close()


if __name__ == "__main__":
    main()
