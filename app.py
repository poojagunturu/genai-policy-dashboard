"""Run the dashboard:  python app.py  [--data PATH] [--port 8000] [--debug]"""

from __future__ import annotations

import argparse
import logging
import os 

from pathlib import Path
from dash import Dash

from dashboard import callbacks, layout
from dashboard.data import DEFAULT_CSV, load

log = logging.getLogger("dashboard")

def create_app(data_path=DEFAULT_CSV) -> Dash:
    df, report = load(data_path)
    if not report.ok:
        log.warning("Data-quality issues: %s", report)
    app = Dash(__name__, title="GenAI Usage & AI Policy Dashboard")
    app.layout = layout.build(report)
    callbacks.register(app, df)
    return app

# Module-level app object: hosting platforms (Posit Connect Cloud, gunicorn) import app.py and look
# for a variable named `app`. Set DATA_PATH to read the CSV from somewhere other than data/.
app = create_app(os.environ.get("DATA_PATH", DEFAULT_CSV))
server = app.server  # the underlying Flask server, for WSGI hosts

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=DEFAULT_CSV, help="path to ai_student_impact_dataset.csv")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    dash_app = app if Path(args.data) == Path(os.environ.get("DATA_PATH", DEFAULT_CSV)) else create_app(args.data)
    dash_app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
