import sys 
from pathlib import Path 
import pandas, streamlit
import aiscorer, fetcher, providers, storage
from streamlit.web import cli 
if __name__ == "__main__":
    app = Path(sys._MEIPASS) / "gui.py"
    sys.argv = ["streamlit", "run", str(app), "--global.developmentMode=false"]
    sys.exit(cli.main())