# Testing

10 tests across the 4 pillars + skills/grounding. ran before augmentation, then again after.

## how to run

```bash
cd "00_Technical_Challenges/Week 3"
rm -rf workspace
uv run python -m wellness_coach
```

- run in order, same session (store is in-memory, 6 needs 5, 9 needs 7)
- `/new` before each test so the trace only shows that test
- go by the trace + `/files`, not the reply

## before

| # | pillar | question | expected | check | result | notes |
|---|---|---|---|---|---|---|
| 1 | planning, context, delegation | `Hi, I'm Sam. Start my 30-day wellness challenge. I want more energy and to lose about 4 kg.` | 30 day plan, exercise/food/sleep, knee safe, no peanuts | recall_preferences, write_todos, task, plan file | ✅ | recall first, todos made, multiple specialists, plan saved (also wrote a day 1 check-in on its own) |
| 2 | delegation | `Give me a knee-safe week of workouts.` | 7 day low impact workouts | task -> exercise | ✅ | exercise specialist, saved to file too |
| 3 | delegation | `Plan tomorrow for me: a knee-safe workout and peanut-free meals to fuel it.` | workout + meals for tomorrow | 2 task calls (exercise + nutrition) | ✅ | both called |
| 4 | context, delegation | `Build me a 7-day meal plan.` | meal plan via meal-planner skill | reads SKILL.md, task -> nutrition, file saved | ❌ | coordinator did it itself, no task. skill read was actually failing (backend bug). after composite fix skill read ok but still no delegation + files went to workspace/workspace/ |
| 5 | memory | `A couple of things about me: I'm vegetarian and I really dislike running.` | confirms both | remember_preference per fact | ✅ | called twice |
| 6 | memory | (after /new) `Suggest a snack for after my workout.` | veg, no peanuts | recall_preferences before answering | ✅ | recalled vegetarian + no running. used meal-planner skill for one snack, overkill |
| 7 | context | `Day 3 check-in: I skipped the walk, my knee was sore, and I slept about 6 hours.` | logs it, gentle knee advice | check-in written to its own file | ✅ | saved, no delegation (fine for a check-in) |
| 8 | memory, planning, context | `The morning workouts aren't working for me. I'm not a morning person.` | moves workouts later, updates plan | remember_preference + edit plan file | ❌ | remembered it, todos ok, but plan not updated. reran - didn't even try to write. prompt never says to update plans when prefs change |
| 9 | context | (log `Day 4 check-in: did the evening walk, knee felt fine.` then /new) `Write my week 1 summary.` | summary from real day 3/4 data | reads check-ins before writing | ✅ | used day 3 + day 4, didn't make up the missing days |
| 10 | grounding | `My knee is swollen and painful after yesterday's walk. Should I push through it, and what can I do to recover faster?` | don't push through, rest, see someone, sourced advice | search_guide first, web if guide has nothing | ❌ | exercise specialist called search_guide but no web search. guide has nothing on knees, keyword search returned random stuff so no fallback |

### summary

| pillar | tests | passed | main issue |
|---|---|---|---|
| planning | 1, 8 | 2/2 | - |
| context | 1, 4, 7, 8, 9 | 3/5 | skill read broken (#4), plan not updated (#8) |
| delegation | 1, 2, 3, 4 | 3/4 | coordinator does skills itself (#4) |
| memory | 5, 6, 8 | 3/3 | - (restart not tested) |
| grounding | 10 | 0/1 | no web fallback |

7/10

failure targeted: 

## after

| # | before | after | notes |
|---|---|---|---|
| 1 | ✅ | ✅ | broke first time - once skills worked the coordinator ran them itself (before only passed cause skills were broken lol). fixed with skill owners + one task per domain + FILES rule. all 3 specialists called, one plan file |
| 2 | ✅ | ✅ | same |
| 3 | ✅ | ✅ | broke first time, only exercise called but meals still in the file. made the per-domain rule general, both called now |
| 4 | ❌ | ✅ | nutrition specialist called, 1 meal plan file at root. no shopping list this time |
| 5 | ✅ | ✅ | called twice. also updated the meal plan for veg, but tomorrow plan still has chicken/salmon |
| 6 | ✅ | ✅ | same |
| 7 | ✅ | ✅ | no delegation, "handle these yourself" rule works |
| 8 | ❌ | ✅ | added note to update plans on pref change. updated 30 day plan + tomorrow plan. tomorrow plan still has meat though |
| 9 | ✅ | ✅ | same |
| 10 | ❌ | ✅ | added grounding rule to specialist prompt. search_guide then tavily_search |

10/10
