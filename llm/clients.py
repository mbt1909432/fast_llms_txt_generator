from openai import AsyncOpenAI
from core.session import Session

_global_openai_async_clients = {}


def get_openai_async_client_instance(session: Session) -> AsyncOpenAI:
    global _global_openai_async_clients
    
    # Create new client if one doesn't exist for this session
    if _global_openai_async_clients.get(session.session_id) is None:
        _global_openai_async_clients[session.session_id] = AsyncOpenAI(
            base_url=session.working_env.llm_base_url,
            api_key=session.working_env.llm_api_key,
            timeout=120.0,  # Set 120 second timeout for LLM requests
            max_retries=3,  # Retry failed requests up to 3 times
        )
    
    return _global_openai_async_clients[session.session_id]

