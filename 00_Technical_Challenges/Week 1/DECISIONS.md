# Decisions

One row one decision. This week is the first one. By Week 5 this file will explain what decisions you made during this bootcamp.

## Retrieval, week 1

**What I changed**

> I changed the number of matching chunks (k) from 3 to 10. Additionally, i modified the prompt to answer strictly what's in the context and not to generate opinions/recommendations based on the context.

**Why**

> Which of your failures it targeted, and the before/after score.

There were two failures majorly:-
- Limited context: Not being able to fetch the relevant chunks to answer the query
- Loose prompt: Although it was still basing answer on the relevant context present, generating a strategy out of it however it was still not part of the context.

**What would change my mind**

> The condition under which you would undo it.

- For increasing the number of relevant chunks, I'd revert it if i switched to a better chunking streategy rather than naive chunking since I feel in that case it might be able to fetch the relevant chunks.
- For modifying the prompt, i might loosen it if I change the scope to also give advices based on the game. Additionally, i'd do this by switching it to a high reasoning model.

