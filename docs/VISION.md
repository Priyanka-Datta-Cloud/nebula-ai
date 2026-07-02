# VISION.md

## The problem

People juggle four different relationships with AI today: a chatbot for general questions,
a separate tool for business work, a separate tool for coding, a separate tool for creative
work — and none of them remember each other or share context. Switching between them means
re-explaining who you are and what you're working on every time.

## What NEBULA is

One AI that holds your context once and applies it everywhere: a Personal Assistant agent
that knows your preferences and goals, and — as later phases land — a Business agent, a
Developer agent, and a Creator agent that draw on that *same* memory instead of starting cold.

## What NEBULA is not

- Not a wrapper UI around a single prompt. Each agent has its own persona, tools, and scope.
- Not a fake-it-till-you-make-it demo. A feature in the product works, fully, or it isn't shipped.
- Not provider-locked. The AI Router talks to a `Provider` interface, not to Gemini directly,
  so the underlying model is an implementation detail, not a commitment.

## Who it's for (first)

Individuals who want a single assistant that actually remembers their goals, preferences, and
ongoing projects across sessions — the seed audience before Business/Developer/Creator expand
the product into team and company use.

## North star

A user should be able to say "remember I prefer concise answers and I'm training for a half
marathon in October" once, and have every future conversation — and eventually every future
module — already know it.
