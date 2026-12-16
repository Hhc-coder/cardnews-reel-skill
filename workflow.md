# Storyboard and execution

Resolve card files relative to the storyboard JSON. A minimal example:

```json
{
  "title": "One accent changes the room",
  "language": "English",
  "style": "Editorial interior photography, white typography, restrained layout",
  "caption": "A few intentional accents can change the mood. AI-generated concepts.",
  "cards": [
    {"headline": "Your room needs one detail", "body": "Start with a calm base.", "visual": "A grey and white reading corner", "image": "cards/01.png", "seconds": 4},
    {"headline": "Add one accent", "body": "Try cobalt blue in a chair or cushion.", "visual": "Same reading corner, cobalt blue chair", "image": "cards/02.png", "seconds": 5},
    {"headline": "Keep the rest quiet", "body": "Repeat the accent in a few small details.", "visual": "Blue cushions and abstract artwork in the same room", "image": "cards/03.png", "seconds": 5},
    {"headline": "Which would you choose?", "body": "Neutral or a touch of blue?", "visual": "A refined blue-accent reading corner", "image": "cards/04.png", "seconds": 4}
  ],
  "sources": []
}
```

For Korean cards, specify exact Korean copy in headline/body and ask ChatGPT
not to invent extra labels, faux chapter names or watermarks. Keep important
copy away from the bottom and right edges occupied by Reel controls.

Commands (replace SKILL with the actual installed skill directory):

```sh
python3 SKILL/scripts/cards.py prompts --plan storyboard.json
python3 SKILL/scripts/cards.py render --plan storyboard.json --output output
python3 SKILL/scripts/cards.py status --output output
python3 SKILL/scripts/cards.py record --output output --account your_account --state submitting
# Only after the uploader visibly verifies success:
python3 SKILL/scripts/cards.py record --output output --account your_account --state published --url https://www.instagram.com/reel/POST_ID/
```

The journal is local coordination, not proof of a post or a transactional lock
across multiple machines. Use a single publisher for each output directory.
After an uncertain submission, open the target account's recent posts and
compare the content before updating the record. Do not invent a post URL.

Existing collectors may be used through their documented interfaces, with an
explicit account and card count. Do not copy personal queue databases, runtime
state, browser profiles or credentials into this skill or a public repository.
