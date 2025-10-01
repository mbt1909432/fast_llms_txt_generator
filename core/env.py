import os
import logging
from dataclasses import dataclass


class TerminalDisplay:
    """ANSI color codes for terminal output formatting"""
    BLUE = "\033[94m"
    BOLD = "\033[1m"
    GREEN = "\033[92m"
    END = "\033[0m"


# Configure global logger with colored output
LOG = logging.getLogger("nano-code")
LOG.setLevel(logging.INFO)
formatter = logging.Formatter(
    f"{TerminalDisplay.BOLD}{TerminalDisplay.BLUE}%(name)s |{TerminalDisplay.END}  %(levelname)s - %(asctime)s  -  %(message)s"
)
handler = logging.StreamHandler()
handler.setFormatter(formatter)
LOG.addHandler(handler)


@dataclass
class Env:
    llm_api_key: str = os.getenv("LLM_API_KEY")
    llm_base_url: str = os.getenv("LLM_API_BASE")
    llm_default_query: str = None
    llm_default_header: str = None
    output_dir = "./output"

    llm_main_model: str = "gpt-4o"  # Alternative: "claude-sonnet-4-20250514"

    coder_template: None = None

    def __post_init__(self):

        if not self.llm_api_key:
            raise ValueError("llm_api_key is not set")
        
        # Create output directory if it doesn't exist
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir, exist_ok=True)

    @classmethod
    def create_env(cls):
        return cls()

