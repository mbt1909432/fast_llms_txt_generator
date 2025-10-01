
import json
import logging


class SessionLogger:
    """
    Session logger
    
    Adds session_id prefix to each session for easy tracking and debugging
    
    Attributes:
        logger: Python standard logging.Logger instance
        session_id: Unique session identifier
    """
    
    def __init__(self, session_id: str, logger: logging.Logger):
        """
        Initialize session logger
        
        Args:
            session_id: Session ID
            logger: Underlying logger instance
        """
        self.logger = logger
        self.session_id = session_id
    
    def debug(self, message: str):
        """Log DEBUG level message"""
        self.logger.debug(json.dumps({"session_id": str(self.session_id)}) + " | " + message)

    def info(self, message: str):
        """Log INFO level message"""
        self.logger.info(json.dumps({"session_id": str(self.session_id)}) + " | " + message)

    def warning(self, message: str):
        """Log WARNING level message"""
        self.logger.warning(json.dumps({"session_id": str(self.session_id)}) + " | " + message)

    def error(self, message: str):
        """Log ERROR level message"""
        self.logger.error(json.dumps({"session_id": str(self.session_id)}) + " | " + message)


