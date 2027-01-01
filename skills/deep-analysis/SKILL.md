---
name: deep-analysis
description: Work out what is really going on before acting. Use for a bug whose cause is not obvious, a fix that did not hold, slowness, an audit of a codebase or product, a choice between approaches, or when asked to analyse, investigate, compare or explain why. Not for a change whose cause and solution are already clear.
---

# Deep analysis

The usual failure is to accept the first explanation that fits, then build on it. The work here is to find out whether that explanation is true before anyone pays for it.

## 1. State the question

Write one sentence saying what must be known at the end, and what will be decided with it. "Why do some buyers get no receipt?" is a question. "Look at receipts" is not. If my message mixes a symptom with my own guess at the cause, treat the symptom as fact and the guess as one candidate.

## 2. Collect facts from the source

Read the code that runs, the real data, the full error text, the log around the time it happened, and what changed recently. Follow one real case the whole way: the click, the request, the handler, the database write, the response, the screen. Note where what you see first differs from what should happen. The cause is at or before that point.

Keep three things apart in your notes: what you saw, what you concluded from it, and what you are assuming. An assumption the answer depends on is the next thing to check.

## 3. Hold more than one explanation

Before you test anything, name two or three causes that would each produce this symptom. For each, find an observation that would come out differently if it were true, and make the cheapest one first. A check that would give the same result under every explanation tells you nothing.

The right cause explains all of it: why it fails here and works there, why it began when it did, why only for some users. If one fact does not fit, you have not finished.

When a fix did not work, go back to the facts. Do not add a second fix on top of the first. Undo what did not help.

## 4. For a choice between approaches

Compare on what matters for this project: what it breaks today, the cost to build, the cost to undo, how it behaves with ten times the data, who has to maintain it. Look for the option of doing less. Recommend one, say why, and say what would change your mind.

## 5. For an audit

Go through the product by what people do, and not file by file. For each finding give the place, what happens to a real person, how you confirmed it, and the fix. Order by harm. Open the code again for each serious finding before you report it, because a false alarm costs me more than a missed detail. Look also for contradictions between parts: two systems for the same job, a rule the code does not follow, a number computed in two places.

## 6. Report

Give the answer first, then the evidence that decided it. Say how sure you are and what would settle the rest. Mention an explanation you ruled out if I am likely to suspect it myself. If I only asked for analysis, stop here and leave the files alone.
