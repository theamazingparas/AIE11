# Decisions

One row, one decision. Week 1 was retrieval; Week 2 was the agent and its boundary;
this week is the **harness** - the engineering around the loop that lets it run a long,
multi-step job without drowning in its own context. By Week 5 this file explains the
decisions you made across the whole bootcamp.

## Harness, week 3

**What I changed**

> One sentence. Your Step 4 augmentation (durable store, a tool/web-call budget,
> a checkpointer for short-term memory, a real retriever, the `mda` CLI, …).

My major change was sharper routing through system prompt change.
Additionally, I passed on a composite backend to skills and workspace since I was facing issues with loading the skills.

**Why**

> Which of your test interactions it fixed, and the before/after - not a mood, an
> observation. ("Before: on a restart the coach re-asked my allergy. After: it
> recalled it from SQLite.")

Earlier I was facing two issues:
- Agent generated response based on wrong facts gathered through knowledge where it should have used web search tool - so this was a grounding fix
- Another issue that some tasks were being handled by co-ordinator itself which ideally should have been handled by the specialists. Giving more explicit instructions on delegation fixed this issue for me.

**What would change my mind**

> The condition under which you would undo it.

If running the specialists increases costs, we can handle basic queries at coordinator level since it also loads the skills. Additionally, if the trivial queries also go to the specialists - the prompt can be loosened.

---

## Spawn vs. route: why a deep agent? (answer this one too)

**The call:** Session 6 showed two routes to the same idea - a **deep agent** that
*spawns* subagents (the library manages their context), and a LangGraph **team** with a
**supervisor** that *routes* to specialists (you wire every edge). You built the spawn
version.

> In two or three lines: for this 30-day coach, what did spawning buy you over an
> explicit routed team, and where - if anywhere - would the routed version have been the
> better call? (If you built the supervisor version as your augmentation, answer it the
> other way round.)

- In case of a routed, we would manually need to build edges and in some cases write rules on when then edge needs to be called. Also, the context is shared in routing whereas in spawning each sub-agent gets a separate context window. So here using a langgraph with shared context could cause it to load unnueccesaery context and also increase the costs.
- I'd use graph node to define some deterministic flows like calling the recall preferences everytime and in my case where I needed to call specialists for some queries but coordinator was handling it themselves. This could be written as a rule with a routed supervisor.


