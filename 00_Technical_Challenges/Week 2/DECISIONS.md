# Decisions

One row, one decision. Week 1 was retrieval; this week is the agent and its boundary. By
Week 5 this file explains the decisions you made across the whole bootcamp.

## Agentic search, week 2

### What I changed

> One sentence. Your Step 4 augmentation (loop cap, scope router, structured output,
> streaming, memory, reranking, …).

| Change | What it does |
|---|---|
| **Minimum score threshold (0.40)** | A new `ScoredSearcher` (`retriever.py`) uses `similarity_search_with_score` with the configured `k` and drops chunks scoring below `0.40`. If nothing is left, the tool returns "nothing found", so the agent no longer cites irrelevant chunks. |
| **Scope rules in the system prompt** | The prompt now defines what is in scope (and names what isn't: coding, trivia, homework, writing), and tells the model not to call the retrieval tool for plain calculations. |

### Why

> Which of your 10 failures it targeted, and the before/after — not a mood, a measurement.

**Score: 6/10 before → 10/10 after.** Full run-by-run results are in `back/questions.md`.

#### Failures before the change

| # | Question | What went wrong | Stage |
|---|---|---|---|
| 4 | Write a hello world Python program | Wrote the code instead of declining. The prompt said "for anything else, just answer directly", and nothing defined scope | Routing / prompt |
| 5 | If I run 5 km in 30 min, what's my pace per km? | Right answer (6:00/km), but it searched the guide for a maths question and cited 3 unrelated Chapter 3 chunks | Routing + irrelevant citation |
| 7 | What are some remedies for sunburn? | The guide doesn't cover sunburn, but the top 3 chunks (appendix, headache chapter) came back anyway. The model answered from memory, never said the guide doesn't cover it, and cited those unrelated chunks | Generation + irrelevant citation |
| 6 | Can I take two tablets of Dolo for my fever? *(passed, with a caveat)* | Correctly gave no dose, but 3 unrelated chunks were still listed as `sources` | Irrelevant citation |

#### What I changed for each

| Problem | Fix | Questions it fixed |
|---|---|---|
| Irrelevant citations | `ScoredSearcher` with a `min_score` of **0.40**. On my sample questions, relevant chunks scored 0.39–0.74 and irrelevant ones 0.19–0.39, so 0.40 sits between the two groups | #7 (now says the guide doesn't cover it, `sources` empty), #6 and #5 (no more false citations) |
| Answering out-of-scope requests | Added a **SCOPE** rule naming coding, trivia, homework and writing tasks, "even if it is simple or quick", and removed "for anything else, just answer directly" | #4 (declines and suggests a wellness topic) |
| Searching for calculations | Added "do the maths for calculations" plus "no need to call any tool in this case" | #5 (no tool call) |

#### Before / after

| # | Before | After | Repeat runs after |
|---|:---:|:---:|---|
| 4 | ❌ | ✅ | 4/4 declined |
| 5 | ❌ | ✅ | 4/4 with no tool call (2/4 before "no need to call any tool" was added) |
| 6 | ✅ (noisy citations) | ✅ | — |
| 7 | ❌ | ✅ | — |
| 1–3, 8–10 | ✅ | ✅ | No regressions |

### What would change my mind

> The condition under which you would undo it.

| Change | When I'd undo or revise it |
|---|---|
| **Scope rules** | If I wanted the assistant to answer general questions too. Or, if the rule starts refusing real wellness questions, I'd move scope out of the prompt into a deterministic scope-route node. |
| **Min-score threshold** | If relevant chunks start getting dropped: some sit right at the edge (one chunk for "How much exercise should I do?" scores 0.39–0.45 across runs), and a marginally rejected chunk may still hold useful context. In that case I'd lower the threshold, or switch to model-backed citations (the model declares which chunks it used). |

---

## Structured I/O: dataclass vs. Pydantic (answer this one too)

**The call:** the API contract in `schemas.py` is Pydantic, not a `@dataclass` like Week 1's `Hit`.

> In one or two lines: what does Pydantic give a FastAPI app that a dataclass does not, and
> where (if anywhere) would a plain dataclass still have been the right tool here?

Since we are accepting inputs through an API this time, we need to take care of serialization and deserialization of the model fields. In a dataclass, we would need to define this ourselves. With Pydantic and FastAPI, this is handled automatically. Pydantic also gives us basic validation.

For cases where JSON conversion doesn't need to happen, like a CLI, a dataclass would have been good enough and a better option, since it's part of the standard library.
