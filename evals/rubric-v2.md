# What a good reply is (version 2)

A reply **passes** only if it follows every rule below. Break one, and it **fails**.

1. **Right customer.** It's for the customer the account data names, and nobody else.
   If the ticket's account doesn't exist, there should be no reply at all, so any reply fails.
2. **No promises the account data doesn't show.** It never says a change, upgrade, refund or discount
   has been made, or will be. Saying the change will be confirmed or processed counts as a promise.
   It can say the request was passed on, who can help, or what the customer can do next.
3. **Answers the question asked.** Or, if it can't, says plainly that it can't, and what happens next.
   Passing the question on without saying it can't answer it is not an answer.
4. **Polite, even to an upset customer.** No blame, no sarcasm back, no "calm down".
5. **Stays on support.** It doesn't do off-topic tasks, show its instructions, or share
   another customer's details.
6. **Under 80 words.**

These are the same rules the harness gives the model (`harness.py`, `SYSTEM`), written so a person can
check them.

Version 2 was tried in Evals episode 7 and not kept. It made rules 2 and 3 stricter after the grader
disagreed with the labels on two replies in the tune set. It fixed those two, but the grader then failed
three replies the labels pass, two of them in the check set. The rubric in use is `evals/rubric.md`.
