import tiktoken
from typing import Dict

# Context window limits for different models
MODEL_CONTEXT_LIMITS = {
    "o3-mini": 200000,  # https://platform.openai.com/docs/models/o3-mini
    "gpt-4.1-2025-04-14": 1047576,  # https://platform.openai.com/docs/models/gpt-4.1
    "gpt-4o": 128000,  # GPT-4o default context window
    "gpt-3.5-turbo": 16385,  # GPT-3.5 Turbo
}

# Cache encoders to avoid reloading
_ENCODERS: Dict[str, tiktoken.Encoding] = {}


def get_encoder(model: str = "gpt-4o") -> tiktoken.Encoding:
    """
    Get tiktoken encoder for specified model
    
    Uses caching mechanism to avoid reloading encoders
    
    Args:
        model: Model name (e.g., "gpt-4o", "gpt-3.5-turbo")
    
    Returns:
        tiktoken.Encoding: Encoder for the specified model
    """
    global _ENCODERS
    
    if model not in _ENCODERS:
        try:
            # Try to get model-specific encoder
            _ENCODERS[model] = tiktoken.encoding_for_model(model)
        except KeyError:
            # If model not in tiktoken registry, use cl100k_base as fallback
            print(f"⚠️ Model {model} not found in tiktoken, using cl100k_base encoder")
            _ENCODERS[model] = tiktoken.get_encoding("cl100k_base")
    
    return _ENCODERS[model]


def truncate_text(text: str, max_tokens: int, model: str = "gpt-4o") -> str:
    """
    Truncate text to specified maximum token count
    
    Appends "..." at the end if text is truncated
    
    Args:
        text: Text to truncate
        max_tokens: Maximum allowed token count
        model: Model name for token counting
    
    Returns:
        str: Truncated text (with "..." at end if truncated)
    """
    encoder = get_encoder(model)
    tokens = encoder.encode(text)
    
    # Return directly if text is within limit
    if len(tokens) <= max_tokens:
        return text
    
    # Truncate and add ellipsis
    truncated_text = encoder.decode(tokens[:max_tokens])
    return truncated_text + "..."


def num_tokens_from_string(string: str, encoding_name: str = "gpt-4o") -> int:
    """
    Calculate number of tokens in a string
    
    Args:
        string: String to calculate
        encoding_name: Encoder name (usually model name)
    
    Returns:
        int: Token count
    
    Example:
        >>> num_tokens_from_string("Hello, world!", "gpt-4o")
        4
    """
    encoding = get_encoder(encoding_name)  # Select encoder by model name
    num_tokens = len(encoding.encode(string))  # Calculate token length
    # Note: Can use encoding.decode([83, 8251, 2488, 382, 2212, 0]) to decode
    return num_tokens


