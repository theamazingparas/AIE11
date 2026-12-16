"""Pillars ①②  + the capstone assembly.  ✏️ YOURS TO WRITE.

This is Deep Agents Task 12 - the one ``create_deep_agent`` call that wires all
four pillars together into the Pocket Wellness Coach:

    ① Planning            -> TodoListMiddleware (the write_todos tool)
    ② Context management  -> the filesystem backend (given, in models.py)
                             + SummarizationMiddleware + ContextEditingMiddleware
    ③ Delegation          -> subagents (subagents.py)
    ④ Memory              -> the store's two tools (memory.py)

    ...plus skills (the shipped skills/ library) and a local guide tool + web
    search as the two grounding sources.

Two functions:

    build_middleware(worker)              -> Pillars ① and ②
    build_wellness_agent(user_id=...)     -> the whole coach

Reference: Deep Agents notebook, Task 2 (TodoListMiddleware), Task 6
(Summarization + ContextEditing), and Task 12 (the complete agent).
"""

from __future__ import annotations

from pathlib import Path

from .knowledge import make_guide_tool
from .memory import build_store, make_memory_tools
from .models import coordinator_model, make_backend, worker_model
from .subagents import build_specialists, SKILLS_DIR
from langchain.agents.middleware import SummarizationMiddleware
from langchain.agents.middleware import ContextEditingMiddleware, ClearToolUsesEdit
from langchain.agents.middleware import TodoListMiddleware
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend, CompositeBackend
from deepagents.middleware import SkillsMiddleware
from langchain_tavily import TavilySearch


ROOT_DIR = Path(__file__).parent.parent

SYSTEM_PROMPT = """You are the Pocket Wellness Coach - a deep agent running a \
30-Day Wellness Challenge for the user.

WORKFLOW for any non-trivial request:
1. recall_preferences to load what you already know about the user.
2. write_todos to lay out the steps, and keep it updated as you work.
3. Delegate domain work - workouts, meal plans, nutrition, sleep, stress - to the
   matching specialist via the task tool. Do not write that content yourself.
4. Skills have owners:
   - wellness-assessment: YOU may run it, but only for intake (understanding
     goals and constraints). It never replaces delegating the domain parts.
   - meal-planner: owned by nutrition-specialist. Delegate and tell it to
     follow the meal-planner skill. Never follow it yourself.
5. Offload long outputs - the 30-day plan, each daily check-in, the weekly
   report - to their own files in the workspace so the chat stays focused.
6. remember_preference whenever the user shares a durable goal, constraint,
   injury, allergy, or preference.
7. Finish with a short summary and the list of files you wrote.

ANY REQUEST THAT SPANS MORE THAN ONE DOMAIN (the 30-day challenge, a day plan,
a week plan, ...):
a. (Optional, 30-day challenge only) run the wellness-assessment skill yourself for intake.
b. Make ONE task call per domain involved: exercise -> exercise-specialist,
   food/meals -> nutrition-specialist, sleep/stress -> mindfulness-specialist.
   Never give one specialist another domain's part, and never write a
   domain's part yourself.
c. Combine their answers into ONE file yourself.

Handle these yourself, without delegating: daily check-ins, remembering and
recalling preferences, weekly summaries from the check-in files, and small
adjustments to an existing plan.

FILES: the workspace root is "/". Save files at the root (e.g. "/meal_plan.md").
If a skill says "workspace/<file>", write "/<file>" instead.

NOTE:
- A changed preference can make a saved plan out of date: read it and update it.
- Before giving factual or health advice yourself, check search_guide; if its
  results don't directly address the question, use tavily_search. Say which
  source you used.

The user is Sam, who has a bad knee (no high-impact work) and a peanut allergy.
"""


def build_middleware(worker) -> list:
    """Return the middleware stack - Pillars ① (planning) and ② (context).

    Args:
        worker: the cheap model, used to run summarization so recaps are cheap.

    Returns:
        A list containing, at minimum:

        - a ``TodoListMiddleware()`` - Pillar ①, adds the ``write_todos`` tool so
          the coach plans the 30 days instead of improvising;
        - a ``SummarizationMiddleware(model=worker, trigger=..., keep=...)`` -
          Pillar ②, recaps old turns once history gets long;
        - (recommended) a ``ContextEditingMiddleware(edits=[ClearToolUsesEdit(
          ...)])`` - clears the heavy bodies of old tool results.

    Hint:
        A 30-day, multi-step, many-tool run is exactly what overflows a plain
        loop. Copy the stack from Deep Agents Task 6 and pick your own
        ``trigger`` / ``keep`` numbers - then justify them in DECISIONS.md.
    """
    todo_list_middleware = TodoListMiddleware()
    summarization_middleware = SummarizationMiddleware(
            model=worker,
            trigger=("tokens", 6000),   # summarize when history crosses ~6k tokens
            keep=("messages", 12),      # always keep the 12 most recent messages intact
        )
    context_editing_middleware = ContextEditingMiddleware(edits=[ClearToolUsesEdit(trigger=5000, keep=3)])

    return [todo_list_middleware, summarization_middleware, context_editing_middleware]


def build_wellness_agent(user_id: str = "sam"):
    """Assemble the complete Wellness Deep Agent - all four pillars in one call.

    Wire together the pieces the other modules give you and hand them to
    ``create_deep_agent``:

        - ``model``       = ``coordinator_model()``
        - ``backend``     = ``make_backend()``          (Pillar ②, given)
        - ``tools``       = the guide tool (``make_guide_tool()``), optional web
                            search, and the two memory tools
                            (``make_memory_tools(build_store(), user_id)``) - Pillar ④
        - ``subagents``   = ``build_specialists(worker_model(), tools=...)`` - Pillar ③
        - ``skills``      = ``[SKILLS_DIR]``
        - ``middleware``  = ``build_middleware(worker_model())`` - Pillars ①②
        - ``system_prompt`` = ``SYSTEM_PROMPT``

    Args:
        user_id: whose long-term memory this coach reads and writes.

    Returns:
        The compiled deep agent (call ``.invoke({"messages": [...]})`` on it).

    Hint:
        This is Deep Agents Task 12. ``from deepagents import create_deep_agent``.
        The store is NOT a ``create_deep_agent`` argument - it reaches the agent
        only through the two memory tools that close over it, so build the store
        once here and pass its tools in ``tools=``.
    """


    store = build_store()
    memory_tools = make_memory_tools(store, user_id)
    guide_tool = make_guide_tool()
    tavily = TavilySearch(max_results=3)
    tools = memory_tools + [guide_tool,tavily]
    skills_backend = FilesystemBackend(
        root_dir=str((ROOT_DIR / "skills").resolve()), virtual_mode=True
    )
    backend = CompositeBackend(
        default=make_backend(ROOT_DIR / "workspace"),
        routes={SKILLS_DIR: skills_backend},
    )
    wellness_deep_agent = create_deep_agent(
        model=coordinator_model(),
        backend=backend,
        skills=[SKILLS_DIR],
        tools=tools,
        subagents=build_specialists(worker_model(),[guide_tool,tavily]),
        middleware=build_middleware(worker_model()),
        system_prompt=SYSTEM_PROMPT,
    )

    return wellness_deep_agent
