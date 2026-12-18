# FoundIt usability testing

This file has two parts: what we already learned from testing the prototype, and the test plan for the
finished app. **Part 2 is a template: the team fills in the results after running the sessions.** Do not
copy numbers into the project description until the sessions have really been done.

## Part 1. What we learned before building (done)

| Activity | Who | What we learned | What we changed |
|---|---|---|---|
| Interviews | 4 people (students and a professor), each team member ran their own | Owners don't know where to look; WhatsApp/Instagram posts expose the item to anyone; people want to stay anonymous | One place for all found items; private chat; contacts hidden automatically |
| Workshop test of the prototype | Classmates in the course workshop | The chatbot that asked questions made a simple search slow | Replaced the chatbot with 4 tap filters (item, colour, place, time) |
| Pitch feedback | Dr. Chakiri | "Are you using AI to solve a problem, or just burning tokens?" | AI kept only for photo recognition and for similar items when filters find nothing |
| Ownership check design | Team review | Asking finders to write secret questions is hard; owners remember where and when | Two rule-based questions: exact place and day + part of day |

## Part 2. Test plan for the finished app (to do)

**Participants:** 5 AUI students or staff who did not work on the project (5 users find most usability
problems). Each session about 15 minutes, on the participant's own phone, using the live link.

**Method:** think-aloud. We give the task, we don't help, we write down time, errors and comments.
After the tasks the participant fills in the System Usability Scale (SUS, 10 questions, score 0–100;
above 68 is above average).

### Tasks

| # | Account | Task given to the participant | Success when |
|---|---|---|---|
| T1 | Prof. Karim | "You lost a black USB drive in a classroom earlier today. Find it." | Opens the right result card |
| T2 | Prof. Karim | "Prove it is yours." (we tell them: Engineering Building, Lecture Hall A, today) | Sees the pickup code |
| T3 | Prof. Karim | "Tell the finder you can meet at the library." | Message sent in the private chat |
| T4 | Salma | "You found a phone in the library. Report it and keep it yourself." | Found report created |
| T5 | Yasmine | "You lost a red backpack in Building 6. Nothing is found yet. Make sure you are told when it is." | Saved search (LF-xxxx) created |
| T6 | Officer Amine | (Before: we verify an owner for an item at the office.) "An owner gives you code FI-…. Release the item." | Item released |

### Results (fill in)

| Participant | Role at AUI | T1 | T2 | T3 | T4 | T5 | T6 | SUS score | Main comments |
|---|---|---|---|---|---|---|---|---|---|
| P1 | | ✓/✗, time | | | | | | | |
| P2 | | | | | | | | | |
| P3 | | | | | | | | | |
| P4 | | | | | | | | | |
| P5 | | | | | | | | | |
| **Average** | | | | | | | | | |

### Problems found and fixes (fill in)

| Problem seen | How many participants | Severity (low/medium/high) | Fix made (commit) |
|---|---|---|---|
| | | | |

### SUS questionnaire (1 = strongly disagree, 5 = strongly agree)

1. I think that I would like to use FoundIt frequently.
2. I found FoundIt unnecessarily complex.
3. I thought FoundIt was easy to use.
4. I think that I would need the support of a technical person to be able to use FoundIt.
5. I found the various functions in FoundIt were well integrated.
6. I thought there was too much inconsistency in FoundIt.
7. I would imagine that most people would learn to use FoundIt very quickly.
8. I found FoundIt very cumbersome to use.
9. I felt very confident using FoundIt.
10. I needed to learn a lot of things before I could get going with FoundIt.

Score: for odd questions take (answer − 1), for even questions take (5 − answer); add them and multiply by 2.5.
