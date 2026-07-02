# UI_GUIDELINES.md

## Design direction

The brief asks for a dark, premium interface (Apple/OpenAI/Linear/Notion/Tesla). Inside that
brief, the one thing NEBULA gets to own is the idea of a **core** — a single intelligence
the whole product orbits. That becomes the signature element: a slowly-breathing gradient
mesh orb ("the Nebula Core"). It appears in exactly three places, scaled to context, so it
reads as a deliberate motif and not decoration: small + static as the sidebar mark, large +
animated in the landing hero, and pulsing (indicating active generation) in the chat
composer. It does not appear anywhere else — restraint is what keeps it a signature.

## Color tokens

| Token | Hex | Use |
|---|---|---|
| `--bg-void` | `#0A0B10` | App background |
| `--bg-surface` | `#14161D` | Cards, panels |
| `--bg-surface-raised` | `#1B1E27` | Modals, dropdowns, hover states |
| `--border` | `#262A35` | Hairline borders, dividers |
| `--text-primary` | `#F4F5F7` | Headings, primary content |
| `--text-secondary` | `#9298A6` | Supporting text, labels |
| `--accent-violet` | `#8B6CFF` | Primary actions, links |
| `--accent-cyan` | `#4DD8E8` | Secondary accent, gradient stop |
| `--accent-magenta` | `#FF6CD9` | Gradient stop only (never solid fill) |

The violet→cyan→magenta gradient is the "nebula" gradient — reserved for the Core motif and
the primary CTA's glow on hover. It is never used as a background fill or text color; that
would dilute it into decoration.

## Typography

- **Display** (`font-display`): Space Grotesk — headings, the agent's name, hero copy.
  Geometric and a little unusual, used with restraint (headings only, never body copy).
- **Body** (`font-sans`): Inter — all paragraph text, UI labels, chat messages.
- **Mono** (`font-mono`): JetBrains Mono — timestamps, tool-call payloads, code blocks,
  anything that's literally data rather than prose.

Type scale: `text-sm` (13px) for metadata, `text-base` (15px) body, `text-lg/xl` for section
headers, `text-4xl/6xl` display for hero only. Headings use `tracking-tight`; body does not.

## Motion

One orchestrated moment per surface, not scattered effects:
- Landing hero: Core orb fades/scales in on load, then breathes continuously (4s ease loop).
- Chat: the Core pulses while a response streams, settles when done — this is the *only*
  loading indicator in chat, replacing a generic spinner.
- Page transitions: opacity + 4px translate, 150ms — fast, not a showpiece.
- Respect `prefers-reduced-motion`: breathing/pulsing degrades to a static state.

## Layout

Sidebar (240px, collapsible) + main content. Sidebar holds the Core mark, primary nav
(Dashboard, Chat, Tasks, Memory, Settings), and is where future module entries (Business,
Developer, Creator) will append once those phases ship — the nav component already accepts
a list, not hardcoded items.

## Component rules

- Buttons: solid violet primary, ghost/bordered secondary. No more than one solid primary
  action visible at a time per view.
- Cards: `--bg-surface` with 1px `--border`, 12px radius, no drop shadows (shadows read as
  dated on a near-black background — depth comes from subtle background-tone steps instead).
- Empty states get a sentence explaining what to do, not a generic illustration.
- Accessibility floor: visible focus rings (`--accent-violet` outline), AA contrast minimum
  on all text tokens above, all interactive elements reachable by keyboard.
