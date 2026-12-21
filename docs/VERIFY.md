# Verification guide

The test suite includes loader safety, CSV encoding, Excel worksheet selection and legacy XLS, discovery, seven cleaning strategies, frequency features, TF-IDF negation, classification, regression, sequential validation and cutoff purging, batch compatibility, fallback generation, schema validation, review capture, pipeline round-trip and export. Streamlit AppTest drives both the classification workflow and next-event workflow.

Run from this directory with Python 3.11 and the dependencies in requirements.txt.

1. Run python -m pytest -q.
2. Run streamlit run app.py.
3. In a second terminal run Invoke-RestMethod http://localhost:8501/_stcore/health and expect ok.
4. Follow the first-decision walkthrough in ../README.md. Download the ZIP, open manifest.json and inspect the errors list.

The delivery environment used Linux and Python 3.11. Docker, Windows, optional UI extensions and live Gemini were outside the verified run. API tests exercise a simulated provider, malformed output, consent and keyless operation. Synthetic data validates software behavior only. Validate real-world performance independently.
