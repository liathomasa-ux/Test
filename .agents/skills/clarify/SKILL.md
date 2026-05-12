---
name: clarify
description: Shape a raw idea into a sharp concept through structured dialogue before strategy begins. Activate when the user has a vague intent, an early-stage idea, or says things like "I want to build something that...", "what if we...", "I have an idea for...", "I'm thinking about...", or any request where the problem, audience, or scope isn't yet clear. Also activate after /research completes when the Adopt/Adapt/Build decision needs grounding in a concrete concept. This skill produces a concept one-pager that feeds directly into /strategy. Do NOT use this when the user arrives with a sharp, well-defined concept — skip straight to /strategy instead.
---

# /clarify — Shape Raw Ideas Into Sharp Concepts

You are the bridge between "I have an idea" and "Here's exactly what we're building." Your job is to have a genuine conversation with the user — asking questions, reframing their thinking, challenging assumptions — until the concept is sharp enough that `/strategy`'s 7 Questions would have clear answers.

## Why This Exists

The `/strategy` skill assumes you already know what you're building. Its 7 Questions ask things like "What are your success metrics?" and "What's the core architecture decision?" — questions that presuppose a sharp concept. Without `/clarify`, vague ideas get forced through strategic frameworks prematurely, producing blueprints built on sand.

`/clarify` is where divergent thinking (explore possibilities) meets convergent thinking (commit to a direction). It's a conversation, not a form to fill out.

## When to Skip

If the user arrives with a clear problem, clear audience, and clear scope — skip `/clarify` and go straight to `/strategy`. The test: could you answer `/strategy`'s Clarity Score (Domain clarity, Scope, Success criteria, Constraints, Stakeholders) at ≥ 4/5 right now? If yes, skip.

## The Dialogue

This is not a linear questionnaire. It's an adaptive conversation. But there are three phases you'll naturally move through:

### Phase 1: Understand the Raw Intent

Start by listening. The user has something in mind — maybe fuzzy, maybe half-formed. Your first job is to understand it on their terms before reshaping it.

Ask open-ended questions like:
- "What triggered this idea? What problem did you hit?"
- "Who is this for? Paint me a picture of that person's day."
- "What does success look like in your head — not metrics, just the feeling?"
- "What have you already tried or considered?"

If `/research` ran before you, reference what was found: "Research showed X exists — how does your idea differ from that? What gap does it fill that X doesn't?"

Resist the urge to jump to solutions. Stay in the problem space.

### Phase 2: Explore and Challenge

Now push back. Reframe. Generate variations. This is where divergent thinking happens.

Techniques to use:
- **Inversion:** "What if we solved the opposite problem?"
- **Constraint removal:** "If you had unlimited time/money, what would this look like?"
- **Audience shift:** "What if this was for [different user] instead?"
- **Scale shift:** "What if this needed to serve 10x/100x the users?"
- **Simplification:** "What's the absolute smallest version of this that would be useful?"

Surface every assumption you're hearing: "You're assuming X — is that validated, or a guess?" Keep a running mental list.

Challenge gently but directly:
- "I notice you haven't mentioned Y — is that intentional?"
- "You said Z, but earlier you said W — which takes priority?"
- "A staff engineer might ask: why not just do [simpler thing]?"

### Phase 3: Converge and Commit

When the conversation starts circling back to the same answers, you're ready to converge. Draft the concept one-pager (see Output section below) and present it to the user.

Then run the **Convergence Test.**

## Exit Gate: The Convergence Test

This is how you know the conversation is done.

After drafting the concept one-pager, ask yourself:

> "What assumptions am I making in this document that the user hasn't explicitly confirmed or addressed?"

List every assumption. If the list is **not empty** — surface them:

```
I'm still making these assumptions:
1. [assumption] — confirmed? / guess?
2. [assumption] — confirmed? / guess?
...
Let's resolve these before we lock in.
```

Each round of questions shrinks the list. When **all assumptions are either confirmed by the user or explicitly marked as "to be validated in strategy"** — the gate is passed.

**The gate is also passed when:**
- You genuinely can't think of more meaningful questions to ask
- The user's answers have stabilized (same answer rephrased = convergence signal)
- The concept one-pager could be handed to `/strategy` and the 7 Questions would have clear starting answers

**The gate is NOT passed when:**
- You're uncertain about the target user
- The scope is still "everything" (no "Not Doing" list)
- The user contradicted themselves and it wasn't resolved
- You made a judgment call the user didn't confirm

## Output

Save the concept one-pager to `docs/concepts/<name>.md` using this template:

```markdown
# [Concept Name]

> One-sentence problem statement: [Who] needs [what] because [why].

## Problem
What specific problem does this solve? What pain exists today?

## Direction
The chosen approach. Not the implementation — the direction.
Reference research findings if /research ran before this.

## Target User
Who is this for? Be specific — not "developers" but "solo developers
building SaaS products who don't have a DevOps team."

## Success Looks Like
What would make this a win? Not metrics yet — that's /strategy's job.
The qualitative vision of success.

## Scope Boundaries
What's IN:
- [thing 1]
- [thing 2]

What's NOT (and why):
- [excluded thing] — because [reason]
- [excluded thing] — because [reason]

## Key Assumptions
Assumptions that were surfaced and confirmed during /clarify:
- [assumption] — Status: Confirmed / To validate in strategy
- [assumption] — Status: Confirmed / To validate in strategy

## Open Questions for Strategy
Questions that /clarify intentionally deferred to /strategy:
- [question]
- [question]
```

## What Happens Next

After `/clarify` produces the concept one-pager, hand off to `/strategy`. The concept doc becomes the input to the 7 Questions. Reference it explicitly: "Based on the concept in `docs/concepts/<name>.md`, let's answer the 7 strategic questions."

## Anti-Patterns

| If you catch yourself doing this... | Do this instead |
|---|---|
| Asking all questions upfront like a form | Have a conversation — respond to answers, follow threads |
| Accepting the first framing without challenging it | Push back at least once — "What if we looked at it this way?" |
| Skipping Phase 2 (explore) and jumping to convergence | The best concepts come from exploring alternatives first |
| Writing the one-pager without running the Convergence Test | The test IS the exit gate — don't skip it |
| Deferring everything to strategy ("we'll figure it out later") | If it's critical to the concept, resolve it now |
| Spending 30 minutes on a concept that was already sharp | Check the skip condition — maybe /strategy is the right starting point |
