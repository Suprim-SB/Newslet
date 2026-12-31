import sys 
from pathlib import Path 
import pandas, streamlit
import aiscorer, fetcher, providers, storage
from streamlit.web import cli 
if __name__ == "__main__":
    app = Path(sys._MEIPASS) / "gui.py"
    sys.argv = ["streamlit", "run", str(app), "--global.developmentMode=false",
                "--theme.base=dark",
                "--theme.primaryColor=#5f6368",
                "--theme.backgroundColor=#000000",
                "--theme.secondaryBackgroundColor=#0d0d0d",
                "--theme.textColor=#e6e6e6"]
    sys.exit(cli.main())