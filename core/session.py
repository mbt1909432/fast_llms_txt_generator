import logging
import uuid
from dataclasses import dataclass, field
from openai import AsyncOpenAI
from core.env import Env
from utils.logger import SessionLogger

from agents import (
    set_default_openai_api,
    set_default_openai_client,
    set_tracing_disabled,
)


@dataclass
class Session:
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    working_env: Env = field(default_factory=lambda: Env.create_env())
    logger: SessionLogger = None
    client: AsyncOpenAI = None

    def __post_init__(self):
        """Initialize session components with timeout configuration"""
        self.client = AsyncOpenAI(
            base_url=self.working_env.llm_base_url,
            api_key=self.working_env.llm_api_key,
            timeout=120.0,  # Set 120 second timeout for LLM requests
            max_retries=3,  # Retry failed requests up to 3 times
        )
        set_default_openai_client(client=self.client, use_for_tracing=False)
        set_default_openai_api("chat_completions")
        set_tracing_disabled(disabled=True)


        # Set up session-specific logger
        base_logger = logging.getLogger(self.session_id)
        self.logger = SessionLogger(self.session_id, base_logger)

    def set_llm_client(self,client:AsyncOpenAI):
        # TODO: FIX_BUG
        self.client=client
        # Configure agents library to use our custom client
        set_default_openai_client(client=self.client, use_for_tracing=False)
        set_default_openai_api("chat_completions")
        set_tracing_disabled(disabled=True)



