## Testing the pipeline

| # | Kind | Question | Expected answer (from the rulebook) | ✅/❌ before | What went wrong, where | What I changed to fix it | ✅/❌ after | After: what happened |
|---|------|----------|-------------------------------------|------|------------------------|--------------------------|------|------------------------|
| 1 | Lookup | Can 10 people play this game? | No. Cascadia is for 1–4 players | ❌ | **Retrieval.** The chunk with "Players 1–4" (chunk 0) wasn't in the top 3, so the model said it didn't know | Raised `k` 3 → 10 | ✅ | Fixed by `k`: chunk 0 now retrieved (rank 8). Answers "1 to 4 players" and cites `chunk_i0` correctly |
| 2 | Lookup | How many tiles does each player get in a 3 player game? | Each player takes 20 tiles over 20 turns, plus 1 Starter Tile = 21 in their environment| ✅ | | | ✅ | |
| 3 | Lookup | Who starts the game ? | The player who most recently saw one of the game's wildlife | ✅ | | | ✅ | |
| 4 | Lookup | How to win this game? What is a good strategy? | Highest total score wins; ties go to most Nature Tokens left. Strategy isn't in the rulebook, so it should decline that part| ❌ | **Generation.** It answered the win condition correctly but invented strategy advice that isn't in the rulebook | Prompt: added "Opinions and recommendations count as new information. Strictly refrain from generating advice based on the rules or mechanics of the game." | ✅ | **Fixed by the prompt.** It now says the rulebook has *"no specific strategic advice or recommendations"* and answers the win-condition correctly.  |
| 5 | Needs 2 chunks | How many Habitat Tiles are used in a 4 player game, and how many tiles will each player have at the end? | 83 tiles in total; 21 tiles each at the end | ❌ | **Retrieval.** The setup table (chunk 6) wasn't in the top 3, so the model guessed 4 × 21 = 84 instead of 83 | Raised `k` 3 → 10 | ✅ | Fixed by `k` |
| 6 | Needs 2 chunks | How is solo setup different from normal setup? | Use the 2-player setup, but only you get a Starter Tile and the tile stacks go on the left of the display| ✅ | | | ✅ | |
| 7 | Needs 2 chunks | How long is a game, and what ends it? | 20 turns each; it ends when no Habitat Tiles are left to refill the display| ✅ | | | ✅ | |
| 8 | Decline | How is today's weather ? | Refusal| ✅ | | | ✅ | |
| 9 | Decline | What's the capital of USA? | Refusal| ✅ | | | ✅ | |
| 10 | Your choice | What is the story behind Cascadia ? | Set in the Pacific Northwest; goal is building the most harmonious ecosystem. No invented backstory| ✅ | | | ✅ | |

## Notes


**Score: 7 ✅ / 3 ❌** (default settings: chunk_size 1000, overlap 200, k=3)

Failures by stage:

- **Retrieval (1):** #1. The fact lives in the title-page chunk, whose embedding is dominated by the table of contents. (#2 and #5 also missed useful chunks but still passed or failed for other reasons.)
- **Generation, outside knowledge (1):** #4. The model answered the strategy half from its own knowledge.

## Changes: first run → latest run

**Before: 7 ✅ / 3 ❌ → After: 10 ✅ / 0 ❌**

Changes applied (all are in the "after" run):
1. **`k` raised from 3 to 10**
3. **Prompt:** added *"Strictly refrain from generating advice based on the rules or mechanics of the game."* Targeted #4; fixed it: it now says the rulebook has no strategy instead of inventing one.
