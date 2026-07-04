from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage, AIMessage
from agent.tools import TOOLS
from agent.memory import get_history, add_messages, clear_history
from config.settings import GOOGLE_API_KEY, GROQ_API_KEY
from config.prompts import SYSTEM_PROMPT
from utils.logger import get_logger

log = get_logger(__name__)


def get_llm(provider: str, model: str):
    """Return the correct LangChain LLM object based on provider."""
    if provider == "Google Gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=GOOGLE_API_KEY,
            temperature=0,
            convert_system_message_to_human=True,
        )
    elif provider == "Groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=model,
            groq_api_key=GROQ_API_KEY,
            temperature=0,
        )
    else:
        raise ValueError(f"Unknown provider: {provider}")


def create_trading_agent(provider: str = "Groq",
                            model: str = "llama-3.3-70b-versatile"):
    llm = get_llm(provider, model)

    # Change 'state_modifier' to 'prompt'
    executor = create_react_agent(
        model=llm,
        tools=TOOLS,
        prompt=SYSTEM_PROMPT  # <-- Change this line
    )

    log.info(f"Agent ready: {provider} / {model}")
    return executor


def run_analysis(executor, symbol: str, capital: float, risk_pct: float) -> dict:
    query = (
        f"Analyze {symbol} for a trading opportunity.\n"
        f"Capital: ${capital:,.0f} | Risk per trade: {risk_pct * 100:.1f}%\n\n"
        f"Use all your tools in order, then give a structured recommendation "
        f"with Signal, Entry, Stop-Loss, Take-Profit, Confidence, and Reasoning."
    )

    # Construct messages payload combining history and the new query
    messages = get_history() + [HumanMessage(content=query)]

    result = executor.invoke({
        "messages": messages
    })

    # The final answer lives in the last message of the returned state
    output_text = result["messages"][-1].content
    add_messages(query, output_text)

    # Extra steps can be parsed out from intermediate tool messages if needed
    return {
        "output": output_text,
        "steps":  [msg for msg in result["messages"] if hasattr(msg, "tool_calls")],
    }


def ask_followup(executor, question: str) -> str:
    messages = get_history() + [HumanMessage(content=question)]
    
    result = executor.invoke({
        "messages": messages
    })
    
    output_text = result["messages"][-1].content
    add_messages(question, output_text)
    return output_text


def reset_agent_memory() -> None:
    clear_history()