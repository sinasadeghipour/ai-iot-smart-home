from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, String
from .database import Base


class CommandLog(Base):
    """Stores user commands, AI-parsed intent, and execution status."""

    __tablename__ = "command_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_text = Column(String, index=True)              # Raw user command text
    ai_device = Column(String)                          # Target device identified by AI
    ai_action = Column(String)                          # Action determined by AI (e.g., on/off)
    status = Column(String)                             # Execution outcome (e.g., Executed/Failed)
    timestamp = Column(DateTime, default=datetime.now)  # Command timestamp