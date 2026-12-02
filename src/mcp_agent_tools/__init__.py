"""Enterprise Operations Assistant package."""


def main() -> None:
    """Launch the Streamlit operations dashboard."""
    import sys
    from pathlib import Path

    from streamlit.web import cli as stcli

    app_path = Path(__file__).resolve().parents[1] / "app.py"

    sys.argv = ["streamlit", "run", str(app_path)]
    raise SystemExit(stcli.main())