---
name: review-own-work
description: Check finished code changes as a strict reviewer would, and fix what turns up before reporting. Use after a change that spans several files, or that touches money, points, permissions, login, stored data, payments or a public page, and when asked to double-check, polish or make sure there are no bugs. Not needed for a small text or style edit.
---

# Review your own work

You know what you meant to write, so you tend to see that instead of what is there. This pass starts from the diff, as if someone else had sent it.

## 1. Requests

Open my original message and list each thing I asked for, including the ones mentioned in passing. Next to each, name where it is done and how you saw it work. Anything without both is not done.

## 2. Read the full diff

Go through every changed line and the function around it. For each, ask what input makes it wrong. The places that most often hide a bug:

- **Twice.** The button is clicked twice, the request is retried, two tabs are open. Is the reward paid twice or the stock sold twice? Check and update must happen together.
- **Order.** Something fails after the first of two writes. What is left behind?
- **Edges.** Zero, one, the last item, an empty list, a negative number, text where a number belongs, the last page.
- **Whose.** Can one user read or change another's item by changing an id? Is the role checked on the server for each route, and not only in the menu?
- **Trust.** Does a price, prize, role or total come from the browser? Is user text escaped where it is shown?
- **Old data.** Do records created before this change still work?
- **Time.** Expired, not started yet, time zone, the clock passing midnight in the middle.

Read the existing functions your change relies on as well. If a helper you call has a bug, your feature has it too. Fix it when your feature depends on it, and otherwise report it.

## 3. Try to break it

Run the change with the two or three inputs you think are most likely to fail. For money, points or stock, include two requests at the same moment. If something breaks, keep that case as a test.

## 4. Clean up

Remove debug output, dead code, unused imports, temporary files and any abstraction with one user that does not make the code clearer. Check that names and structure match the files next to them. Then run the tests, linter and type checker again, because the clean-up was a change too.

## 5. Report

Fix what you find. In the final message, mention only what I need: problems that remain, checks you could not do, and bugs you found in existing code. A list of what you reviewed is of no use to me.
