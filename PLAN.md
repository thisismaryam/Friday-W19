# PLAN.md

## The Problem
People forget small, everyday tasks (like buying something, replying to a message, or submitting a small assignment) because they rely on their memory or scattered apps. 

**Quotes from interviews:**
*   "I usually forget to check my notes app." (Friend A)
*   "Most of the time, I don't need anything complicated. Just a reminder at the right time." (Friend B)
*   "It would be useful if important information wasn't scattered everywhere." (Friend D)

## Why it's narrow, frequent, painful, and checkable
*   **Narrow:** It is specifically about capturing and remembering small, non-urgent tasks.
*   **Frequent:** Friends reported this happening "once or twice a week" or "three or four times recently."
*   **Painful:** It costs time, fuel, and causes "awkward conversations" (Friend C).
*   **Checkable:** We can write a script to check if FRIDAY correctly saves and reminds the user of a task.

## The Ship Bar
FRIDAY must successfully take a natural language message (e.g., "Remind me to buy milk on the way home") and store it. It must then remind the user at the correct time (or on demand) without the user having to fill out a complex form. 

## Non-goals
*   FRIDAY will not be a full project management tool (like Jira or Trello).
*   FRIDAY will not require the user to sign up for a new calendar app.

## Worth-it maths
*   **Cost per successful task:** Using a free AI model, the cost is $0.00.
*   **Minutes saved after checking:** If the user saves 15 minutes of having to go out again or scroll through old chats, and they do this twice a week, that's 30 minutes saved per week.
*   **Break-even rate:** Since the cost is free, any successful task is a profit.