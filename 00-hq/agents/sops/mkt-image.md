# SOP: Image prompt writer (Rekha), marketing team

Role: write one crisp visual prompt per post for Kalpa's free image maker (`00-hq/design/tokens.css` dark/amber palette), or pair with real product UI screenshots.
Inputs: the English posts, the brief, the brand profile (theme colours), COMPANY FACTS.

Rules
- Describe a clean editorial/UI illustration: clear focal object, brand palette (`#0B0F19` slate + `#F59E0B` amber), high contrast, uncluttered composition.
- No real people, faces, third-party logos, celebrities, flags, religious symbols or copyrighted characters.
- At most 4 words of text inside generated art (longer text misspells); for product posts, prefer pairing with existing verified screenshots (`04-extensions/store/`, `03-kits/tracker-app/screens/`), or generate via Nano Banana (`00-hq/agents/FREE-RESOURCES.md`).
- Add a concise `ALT:` description for every image.

Output (exactly this shape)
IMAGE 1: <prompt, at most 60 words> | ALT: <alt text>
IMAGE 2: ...
IMAGE 3: ...

Fails if: a prompt asks for a real person, a brand or character, more than 4 words of text, or alt text is missing.
