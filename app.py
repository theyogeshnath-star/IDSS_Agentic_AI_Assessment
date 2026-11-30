"""Main entry point for the AI Business Assistant Streamlit application."""

import sys
from frontend.chat_interface import render_chat_app

# Detect whether we are currently executing inside Streamlit's script runner
try:
    from streamlit.runtime.scriptrunner import get_script_run_ctx

    _is_running_in_streamlit = get_script_run_ctx() is not None
except Exception:
    _is_running_in_streamlit = False

if __name__ == "__main__" and not _is_running_in_streamlit:
    # If launched with standard 'python app.py', bootstrap the Streamlit CLI
    from streamlit.web import cli as stcli

    sys.argv = ["streamlit", "run", __file__]
    sys.exit(stcli.main())
else:
    # Running inside Streamlit: render the chat application
    render_chat_app()
