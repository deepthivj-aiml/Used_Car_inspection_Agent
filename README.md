# VeriCheck

VeriCheck is a used EV intelligence platform that combines scraping, vision-style condition scoring, battery-health estimation, pricing heuristics, and a ranked recommendation workflow.

## Structure

- `server.py` exposes a small MCP-style tool layer.
- `agents/` contains the sequential workflow for scraping, vision, battery, OEM ceiling, pricing, and ranking.
- `data_pipeline/` contains scraper stubs, data-quality checks, preprocessing, feature engineering, and image download helpers.
- `databricks/` contains notebook-style pipeline modules and a sample workflow definition.
- `dashboard/streamlit_app.py` provides a simple Streamlit demo UI.

## Run locally

1. Install dependencies:
   `py -3 -m pip install -r requirements.txt`
2. Run the Used Car Inspection dashboard:
   `py -3 -m streamlit run dashboard/streamlit_app.py`
3. Run the TwinCam Face & Body Digital Twin Avatar web app:
   `py -3 -m streamlit run twincam_app.py` (or double-click `run_twincam.bat`)
4. Run the unit tests:
   `py -3 -m unittest discover -s tests -v`

## Notes

The initial implementation uses deterministic, demo-ready logic so it can run without live marketplace access or external API credentials. The architecture is set up so the heuristics can be swapped for real scraping and model-serving integrations later.
