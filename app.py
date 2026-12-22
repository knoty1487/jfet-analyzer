from __future__ import annotations

from flask import Flask, jsonify, render_template, request

from src.fet_model import CASES, DEFAULTS, analyze

app = Flask(__name__)
# Always serve fresh static assets during local lab use.
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0


@app.get("/")
def index():
    return render_template("index.html", cases=CASES, defaults=DEFAULTS)


@app.get("/api/cases")
def cases():
    return jsonify({"cases": CASES, "defaults": DEFAULTS})


@app.post("/api/analyze")
def api_analyze():
    payload = request.get_json(silent=True) or {}
    result = analyze(payload)
    return jsonify(result)


if __name__ == "__main__":
    # Use 0.0.0.0 not needed; localhost is enough for local lab/demo.
    app.run(host="127.0.0.1", port=5006, debug=False)
