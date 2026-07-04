# Memory is managed directly via HumanMessage/AIMessage lists
# in trading_agent.py — no deprecated imports needed here.

from langchain_core.messages import HumanMessage, AIMessage

# Global chat history store (list of message objects)
_chat_history: list = []

MAX_HISTORY = 20  # keep last 20 messages (10 exchanges)


def get_history() -> list:
    return _chat_history


def add_messages(human: str, ai: str) -> None:
    global _chat_history
    _chat_history.append(HumanMessage(content=human))
    _chat_history.append(AIMessage(content=ai))
    # Trim to window size
    if len(_chat_history) > MAX_HISTORY:
        _chat_history = _chat_history[-MAX_HISTORY:]


def clear_history() -> None:
    global _chat_history
    _chat_history = []