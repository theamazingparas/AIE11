"""Stage 5: turn retrieved chunks into an answer.

YOUR CODE GOES HERE. The prompt is yours to write — it is the cheapest thing
in the pipeline to change and often the most effective.
"""

from .index import Hit, client

CHAT_MODEL = "gpt-4.1-mini"

RAG_SYSTEM_TEMPLATE = """You are a helpful rules assistant for the board game Cascadia. You answer questions about how to play, based strictly on excerpts from the official rulebook provided as context.

Instructions:
- Only answer using information from the provided context. Opinions and recommendedations count as new information. Strictly refrain from generating advice based on the rules or mechanics of the game.
- If the context doesn't contain the rule needed, respond with "I don't have information about that in the Cascadia rulebook"
- Be precise about numbers, counts, and conditions (e.g. how many tokens, when a rule applies, exceptions)
- If a rule differs between game modes (standard, solo, family, intermediate variants), say which mode your answer applies to
- Cite the chunk your answer comes from using its label, e.g. [chunk 3]
- Keep responses {response_style} and {response_length}
- Do not use outside knowledge of Cascadia or other games, even if you think you know the rule
- Only provide answers when you are confident the context supports your response"""

RAG_USER_TEMPLATE = """Context Information:
{context}

Number of relevant sources found: {context_count}
{similarity_scores}

Question: {user_query}

Please provide your answer based solely on the context above."""

def build_messages(question: str, hits: list[Hit]) -> list[dict]:
    """Assemble the messages list sent to the chat model.

    Args:
        question: the user's question.
        hits: what search() returned. May be empty.

    Returns:
        A list of {"role": ..., "content": ...} dicts — a system message
        setting the rules, and a user message carrying the context and the
        question.

    Three things your prompt has to decide, and they are real decisions:
      1. How do you label each chunk in the context so the model can refer to
         it? (hit.chunk_id exists for this.)
      2. What should it do when the context does not contain the answer? Say
         so explicitly, or it will answer from the nearest chunk regardless.
      3. What happens when `hits` is empty? Write that branch deliberately.

    Hint: Session 2's RAG_SYSTEM_TEMPLATE is a good starting point, and a
    better one once you have read Step 3's failures and edited it.
    """

    context_prompt = ""
    similarity_scores = []

    for hit in hits:
        context_prompt += f"[Source chunk_i{hit.chunk_id}]: {hit.text}\n\n"
        similarity_scores.append(f"Source chunk_i{hit.chunk_id}: {hit.score:.3f}")

    if context_prompt == "":
        context_prompt = "CONTEXT_NOT_AVAILABLE"

    system_prompt = RAG_SYSTEM_TEMPLATE.format(
        response_style= "friendly",
        response_length= "detailed")

    user_prompt = RAG_USER_TEMPLATE.format(user_query= question,
            context= context_prompt.strip(),
            context_count= len(hits),
            similarity_scores= f"Relevance scores: {', '.join(similarity_scores)}")

    return [{
        "role":"system",
        "content": system_prompt
    },{
        "role":"user",
        "content":user_prompt
    }]


def answer(question: str, hits: list[Hit]) -> str:
    """Call the chat model and return its reply as a string.

    Hint: `client().chat.completions.create(model=CHAT_MODEL, messages=...)`,
    then dig out `.choices[0].message.content`. Look up what `temperature`
    does to your results when you run the same question twice.
    """

    messages = build_messages(question=question, hits=hits)
    response = client().chat.completions.create(
        model=CHAT_MODEL,
        messages=messages
    )

    return response.choices[0].message.content
