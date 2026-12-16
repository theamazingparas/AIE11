"""Pillar ③ - Delegation: specialists the coordinator can spawn.  ✏️ YOURS TO WRITE.

A single agent with "exercise + nutrition + sleep + research" crammed into one
prompt gets muddled and its context fills with everyone's tool output. The Deep
Agents answer (Task 7, Task 12) is **subagents**: the coordinator hands a sub-job
to a specialist that runs in its *own fresh context window* via the built-in
``task`` tool, and only the specialist's answer comes back - not its scratch work.

A subagent is just a dict. You return a list of them.

Reference: Deep Agents notebook, Task 7 (``research_subagent`` / ``writing_subagent``)
and Task 12 (the ``specialist(...)`` helper building three domain experts).
"""

from __future__ import annotations

from langchain_openai import ChatOpenAI

SKILLS_DIR = "/skills/"

def specialist(worker: ChatOpenAI, name, desc, expertise, tasks, tools: list):
    return {
        "name": name,
        "description": desc,
        "system_prompt": (
            f"You are a {expertise} specialist for a wellness coach. You help users with queries related to {tasks}. Give concise, "
            f"evidence-based, practical guidance. Respect the user's constraints "
            f"(bad knee: no high-impact; peanut allergy: no peanuts).\n\n"
            f"GROUNDING - for any factual or health advice:\n"
            f"1. Call search_guide first.\n"
            f"2. Judge the results: do they DIRECTLY address the user's specific question "
            f"(the same body part, symptom, or topic)? Keyword matches on unrelated topics "
            f"do not count.\n"
            f"3. If not, call tavily_search before answering.\n"
            f"4. Say which source your advice comes from (the guide or the web). Never "
            f"present your own knowledge as if it came from a source.\n\n"
            f"SAFETY: for pain, swelling, or injury, never advise pushing through. "
            f"Recommend rest and a professional if symptoms persist or worsen."
        ),
        "tools": tools,
        "model": worker,
        "skills": [SKILLS_DIR],
    }


def build_specialists(worker: ChatOpenAI, tools: list | None = None) -> list[dict]:
    """Return **at least two** specialist subagent definitions.

    Each specialist is a dict with these keys:

        - ``name``:         short identifier the coordinator delegates to.
        - ``description``:  one line - *when* the coordinator should pick this one
                            (the coordinator routes on this, so make it crisp).
        - ``system_prompt``: the specialist's focused instructions, including
                            Sam's constraints (bad knee → no high-impact;
                            peanut allergy → no peanuts).
        - ``model``:        the ``worker`` model (cheap, context-isolated).
        - ``tools``:        (optional) tools this specialist may use, e.g. web
                            search or the guide tool from ``tools``.

    Args:
        worker: the cheap model to staff specialists with.
        tools: shared tools (guide search, web search) you may hand to specialists.

    Returns:
        A list of two or more such dicts. The 30-Day Challenge wants at least an
        **exercise** specialist and a **nutrition** specialist; a **mindfulness
        / sleep** one is a natural third.

    Hint:
        Keep each prompt narrow - that focus is the whole point. Copy the shape
        from Deep Agents Task 12's ``specialist(name, desc, expertise)`` helper,
        then write prompts in your own words.
    """
    return [
        specialist(worker, "exercise-specialist",
                   "Use for any workout plan, exercise selection, form, sets/reps, or knee-safe movement question.",
                   "exercise science", "workout plans, proper exercise forms, etc.", tools),
        specialist(worker, "nutrition-specialist",
                   "Use for any meal plan, meal or snack ideas, recipes, shopping list, or diet question (allergy-aware).",
                   "nutrition", "nutrition plans, recipes, fasting techniques, cheat meals, healthier junk alternatives, etc.", tools),
        specialist(worker, "mindfulness-specialist",
                   "Use for any sleep, stress, meditation, journalling, or mental-wellness question.",
                   "mindfulness", "meditation, journalling, gratitude, sleep hygiene and practices", tools),
    ]
