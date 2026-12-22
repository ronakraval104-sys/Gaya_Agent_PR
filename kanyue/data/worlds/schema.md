# World packs

A world pack is a **rendering** of `contest-rules.json` into a setting. The story logic
never changes; the vocabulary, social texture and sensory palette do.

```
contest-rules.json          fixed canon (11 rules, immutable)
        ↓ render
packs/<skin>.json           one skin: terms, ladder, institutions, economy, texture
        ↓ compile
bible/world.json            the rendered world for THIS story
```

**One pack per story.** A story declares `world.primary` and may declare `accents`.
`bible_lint` fails any proper noun, title or institution that belongs to an undeclared
skin. An undeclared hybrid is a defect; a declared one is a choice.

## Required fields

| Field | Type | Rule |
|---|---|---|
| `id` | str | matches filename |
| `label` | str | human name |
| `terms` | map | contest-canon term → this skin's term. **All 11 rule renders must be resolvable.** |
| `paths` | obj | `physical`, `spirit`, `merge` — the three names the whole story hangs on |
| `social_ladder` | list | ordered, lowest → highest; each with `title` and `can_address` |
| `institutions` | list | 5–8, each with `name`, `stake`, `leverage` |
| `economy` | obj | currency, exchange examples, what money actually buys |
| `naming` | obj | `style`, `sample_given`, `sample_family`, `honorifics`, `forbidden` |
| `texture` | obj | `food`, `oaths`, `funerals`, `greetings`, `insults` — the narration layer |
| `tropes_that_land` | list | 6+ shapes that work in this skin |
| `tropes_that_fail` | list | 5+ shapes that read as a different skin or as a cliché |
| `banned_shapes` | list | tokens/patterns that reveal the wrong tradition |
| `avoid_topics` | list | live wires the model must not improvise |
| `sensory_palette` | list | 8–12 concrete nouns a narrator can say aloud |

## Adding a world

Write one JSON file. No new agent, no new script. That is the whole point.
