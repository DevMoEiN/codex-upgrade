---
name: complete-feature
description: Plan, build and check a user-facing feature so people can find it, use it from start to end, and manage it. Use when adding or extending a feature, page, panel, admin section, menu item, button or bot flow, when asked where something should go, or when asked what is missing or unfinished in a site, app or bot. Not for a one-line fix, a pure refactor or a question.
---

# Complete feature

A feature can pass every test and still be useless, because nobody can find it or the flow stops halfway. In one real project a prize wheel had perfect payouts and a button in the admin panel, but members saw a link only while an event was live. With no event running, the owner searched the site and concluded it had never been built.

## 1. Make the coverage list

Do this before the first edit, because it is the step that decides whether the result feels finished.

Pick the existing feature most like the new one. Search the whole codebase for its route, its name and its functions, and write every place it appears into your plan. Typical places:

- account menu, mobile menu, footer, home page, dashboard, profile, search
- admin navigation, admin overview, permissions
- notification to the person, log or audit entry, history or report
- settings, seed data, tests, project guide

Each hit becomes one line in the plan: **add the same for the new feature**, or **skip, because …**. "Did not think of it" is what this list prevents. If the similar feature sends a notification and has a card on the dashboard, yours needs both, or a reason.

Read the helper functions you will call, all the way through. A bug in one of them is now a bug in your feature.

## 2. Walk the flow on paper

For each person (visitor, member, the other party, admin):

- Where are they when they want this, and what do they click?
- What do they see after it works, and how do they come back to it tomorrow?

For each status of the main object (draft, live, paused, finished, refused, expired): who acts next, with which button, and who is told? A status with no button for anyone is a dead end.

For each link or section shown only under a condition: what is there when the condition is false? Prefer keeping the link and explaining on the page: "No event is running now." If it must be hidden, say so on the admin page, next to the control that brings it back. A result or prize a person already has stays visible after the feature is switched off.

For each admin setting: where do members see its effect? For each member action: where does the admin see it?

## 3. Decide what the product needs beyond the literal request

Short requests leave out what everyone would expect. Ask: if the owner opened this next to the best product of its kind, what would look obviously missing? For a prize wheel: an admin wants to name prizes, make the big one rare and see who won. Members want to know the chances and to see their prize afterwards.

Include what the feature is incomplete without. Mention the rest in one line and do not build it.

## 4. Place it and make it look right

- Put the action where the person already is, next to the thing it acts on. Things people return to go in the menu, on desktop and mobile. News goes on the home page as well, and never only there.
- Each screen has one main button. Less common actions are quieter. Destructive ones are separate and ask first.
- Labels say what happens: "Send to buyer", not "Submit".
- Reuse the project's components, colours and spacing. Keep the design of existing menus: add your link in their style.
- Design the empty, success, error and signed-out states too, with the way forward in each. Keep what the person typed after an error.
- With a reference image, put your screenshot beside it and compare layout, proportion, spacing, type and colour.

Permissions, prices, prizes and limits are enforced on the server.

## 5. Use it like a person

Build one thin path end to end first, then widen it. When it works, run it and, as each person:

1. Start from the home page and reach the feature only by clicking. Do not type its address.
2. Finish the task, then find the result again from the home page.
3. Repeat at 360px wide and look at the screenshot for overlap, cut-off text and sideways scrolling.
4. Turn the condition off and look again.
5. Refresh halfway, press back, submit twice, and open another person's item by address.

If no browser is available, fetch the pages over HTTP as each person and follow the links in the HTML. Say in the final message what you did not see on a screen.

## 6. Close the list

Return to the coverage list and to my original message. Every line is done and seen working, or has a reason. Then tell me, in a few sentences:

- where each person finds it, as clicks: "Account menu ← Prize wheel"
- when it is not visible or not usable, and how to turn it on
- bugs you met in existing code, with their effect
- anything unfinished or unchecked

## When asked to review instead of build

Apply the same questions to what exists and change nothing. List, in order of harm: features with no way in, flows that stop halfway, statuses where nobody can act, settings with no visible effect, two features doing one job under different names, broken links, and screens that fail on a phone. For each, give the page, what the person experiences, and the fix.
