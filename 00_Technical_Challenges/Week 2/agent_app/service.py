"""Stage 4: run the agent and shape its messages into the AskResponse contract.

`build_agent` is written for you (it just composes your three stubs). `answer_question`
is YOURS — and it is the real lesson of the week: an agent emits a sprawling list of
messages; an API promises one clean, validated object. You close that gap here.
"""

from pathlib import Path

from langchain_core.messages import HumanMessage,ToolCall
from langchain_core.runnables import Runnable

from .graph import build_agent_graph
from .index import build_retriever
from .schemas import AskRequest, AskResponse, Source, TraceStep
from .tools import build_web_search_tool, make_search_tool, WELLNESS_SEARCH_TOOL_NAME
import re

MIN_SCORE = 0.40


def build_agent(corpus_path: Path, k: int = 3) -> Runnable:
    """Compose the three stubs into one ready agent. Called ONCE at startup by api.py.

    This is the plumbing that shows how your pieces fit: an index -> a tool over it ->
    a graph that can call the tools. It will raise NotImplementedError until the three
    stubs it calls are filled in.

    The agent gets a second source for free: `build_web_search_tool()` (written for you)
    returns a Tavily tool when `TAVILY_API_KEY` is set, and `None` otherwise. We append it to
    the tool list, so the agent can reach the live web the moment you add a key — and the graph
    needs no change, because `build_agent_graph` takes the whole list.
    """
    retriever = build_retriever(corpus_path, k=k, min_score=MIN_SCORE)
    search_tool = make_search_tool(retriever)
    tools = [search_tool]
    web_search = build_web_search_tool()  # None unless TAVILY_API_KEY is set
    if web_search is not None:
        tools.append(web_search)
    return build_agent_graph(tools)


def build_tool_call_details(tool_calls: list[ToolCall]) -> str:
    detail = ", ".join(f'{tc["name"]}({tc["args"]})' for tc in tool_calls)
    return detail

PREVIEW_CHARS = 160

_SOURCE_BLOCK = re.compile(
    r"\[source chunk_id=(?P<chunk_id>\d+) score=(?P<score>-?\d+(?:\.\d+)?)\]\s*"
    r"(?P<text>.*?)"
    r"(?=\[source chunk_id=|\Z)",
    re.DOTALL,
)

def parse_source_message(content: str) -> list[Source]:
    """Parse a wellness-search ToolMessage's content into Source objects."""
    return [
        Source(chunk_id=int(cid), score=float(score), preview=text.strip()[:PREVIEW_CHARS])
        for cid, score, text in _SOURCE_BLOCK.findall(content)
    ]


def answer_question(request: AskRequest, agent: Runnable) -> AskResponse:
    """Run the agent for one question and build the AskResponse.

    Args:
        request: the validated AskRequest (question + k).
        agent: the compiled graph from build_agent().

    Returns:
        An AskResponse: the final answer, whether retrieval was used, the cited sources,
        and the trace.

    Walk the message list the agent returns and pull four things out of it:

      result = agent.invoke({"messages": [HumanMessage(content=request.question)]})
      messages = result["messages"]

      1. answer         -> the last message's `.content`.
      2. trace          -> one TraceStep per interesting message: an AI message with
                           `.tool_calls` is a "agent" step whose detail names the tool and
                           args; a ToolMessage is a "tools" step whose detail is its result.
      3. used_retrieval -> True if the wellness search tool appears anywhere in the trace.
                           Match it by name: `tools.WELLNESS_SEARCH_TOOL_NAME`.
      4. sources        -> parse the ToolMessages. Each block the tool emitted starts with
                           `[source chunk_id=<n> score=<x>]` (see tools.SOURCE_LINE), followed
                           by the chunk text. Turn each block into a Source(chunk_id, score,
                           preview=<first ~160 chars>). This is exactly the structured-output
                           seam from the notebook: messy text in, typed objects out.

    If web search is enabled (a `TAVILY_API_KEY` is set), its ToolMessages show up in the trace
    too — but they don't match `SOURCE_LINE`, so a parser that keys off that prefix naturally
    skips them. That's correct: `sources` cite the guide; the web step is visible in `trace`.

    Hint: message role is `getattr(msg, "type", None)` -> "human" | "ai" | "tool". Tool calls
    live on `getattr(msg, "tool_calls", None)`. A ToolMessage carries `.name` and `.content`.
    Keep this function pure data-shaping — no model or retriever calls happen here.
    """

    response = agent.invoke({"messages": [HumanMessage(content=request.question)]})
    trace_steps = []
    sources = []
    answer = ""
    retrieval_used = False
    for msg in response["messages"]:
        if msg.type == "ai":
            tool_calls = getattr(msg, "tool_calls", None)
            if not tool_calls:
                answer = msg.content
            else:
                step = TraceStep(
                    node="agent",
                    detail=build_tool_call_details(tool_calls)
                )
                trace_steps.append(step)
        elif msg.type == "tool":
            step = TraceStep(
                node="tools",
                detail=msg.content
            )
            trace_steps.append(step)
            if msg.name == WELLNESS_SEARCH_TOOL_NAME:
                retrieval_used = True
                sources_used = parse_source_message(msg.content)
                sources = sources + sources_used


    ask_response = AskResponse(
        answer=answer,
        used_retrieval=retrieval_used,
        sources=sources,
        trace=trace_steps
    )

    return ask_response
