# AI-RAG · Week 15 — Activity: The Memory-Honesty Drill

> **Mandatory hands-on · ~30–40 min · fully offline (no API key).**
> Run the memory ON-vs-OFF comparison on a labelled golden set, classify each
> question's effect, and reach an honest verdict. This bakes in the week's whole
> point: **prove memory helps before you adopt it** — and be willing to scope it
> down or drop it.

Effects: memory **helps** when ON is right and OFF is wrong; **hurts** when ON is
wrong (a stale stored fact) and OFF is right; **neutral** when both are right (but ON
still costs more tokens). Reference: `docs/when_not_to_use_memory.md`.

---

## Part 1 — Run the comparison

```bash
python3 scripts/memory_eval.py compare        # the on/off table + the verdict
python3 scripts/memory_eval.py run Q1         # one question, both modes, with answers
python3 scripts/memory_eval.py grade Q1 helps # check your classification
```

Work through all nine questions. For each, decide the effect, then check yourself.

**Fill in this table** (this is your submission):

| ID | Kind | Effect (helps / hurts / neutral) | Why (one line) |
|----|------|----------------------------------|----------------|
| Q1 | preference | | |
| Q2 | preference | | |
| Q3 | stateless | | |
| Q4 | stateless | | |
| Q5 | stateless | | |
| Q6 | stateless | | |
| Q7 | stateless | | |
| Q8 | stale | | |
| Q9 | stale | | |

## Part 2 — Read the verdict

Run `compare` and read the summary line. Answer, in 2–3 sentences:

- Did memory improve **correctness** overall? By how much?
- What did it do to **cost**?
- Which single category was memory good for, and which did it actively hurt?

## Part 3 — Make the call for your capstone

Using the four criteria in `docs/when_not_to_use_memory.md`, decide for **your own**
capstone: keep memory, drop it, or limited scope? Justify in 2–3 sentences —
specifically:

- What's your capstone's **repeat-question rate** (do users come back)?
- Is there a **stable** fact worth remembering (a preference), or mostly **changing**
  state (which goes stale)?
- Any **PII** you'd be persisting?

State a verdict and the one number or fact that drives it.

---

## What to submit

1. The completed **nine-row effect table** (Part 1).
2. Your **verdict reading** of the comparison (Part 2).
3. Your **capstone memory decision** with its justification (Part 3).

## Done when…

- [ ] All nine questions graded correct with `memory_eval.py grade`.
- [ ] You can state, from the numbers, whether memory helped overall and what it cost.
- [ ] You've made a keep / drop / limited call for your capstone, tied to a criterion.

*Why this matters:* Lab Steps 2–3 ask you to run this measurement on **your own**
golden set and record an honest verdict in the ADR. This drill is the pattern —
and "memory hurts, so I'm dropping it" is a perfectly good engineering answer.

### Part 3 – Capstone Memory Decision

**Decision: LIMITED MEMORY**

My AI Project Management Knowledge Assistant is expected to be used regularly by the same project manager across multiple sessions, approximately weekly. Therefore, there is a reasonable opportunity to benefit from remembering stable user preferences, such as preferred report format, language and summary structure.

However, project information such as current project status, JIRA ticket updates, risks, issues and release information changes frequently. Storing these details in long-term memory could result in stale information and incorrect recommendations. The assistant should retrieve the latest information from authoritative project documents and systems instead.

I will also avoid persisting unnecessary PII or confidential project information in user memory.

**Final verdict: LIMITED MEMORY.**

**Key fact driving the decision:** The expected weekly repeat usage supports remembering stable preferences, but frequently changing project information makes unrestricted memory risky.