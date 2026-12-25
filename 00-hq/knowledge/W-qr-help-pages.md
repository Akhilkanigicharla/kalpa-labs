# W-qr-help-pages · Kalpa QR: five help answers for a shop

_Agent: Kavi · model gemini-3.5-flash-lite · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-25T08:55:38Z · status: waits for the free editor (closer.py)_

Here are five help answers based on the repository files:

1. **Which code to choose**
According to `08-microapps/qr/README.md`, you can make static QR codes for web links, UPI payments, Wi-Fi logins, plain text, and phone numbers. If you need to change the destination link later after printing, `08-microapps/qr/README.md` describes Pro dynamic codes that point to a redirect link you can edit. **UNVERIFIED**: Most retail shops start with a basic static code.

2. **How big to print it**
**UNVERIFIED**: Based on standard print practices and the SVG/PNG export formats mentioned in `08-microapps/qr/README.md`, a printed code should measure at least two by two inches so nearby phone cameras read the pattern clearly. Always scan a test print with your own phone before mass printing.

3. **Why a code does not scan**
`08-microapps/qr/README.md` notes that codes undergo payload validation and light-and-dark contrast testing. If scanning fails, check for ink smudges, glossy reflections, or low contrast on the paper. **UNVERIFIED**: Ripped paper or very dim room lighting also prevents phone cameras from detecting the squares.

4. **How to change where a printed code goes**
Per `08-microapps/qr/README.md`, static codes cannot change their destination because the target data lives entirely inside the image. To change a destination after printing, you must use a Pro dynamic code pointing to a short link. `08-microapps/qr/README.md` states that re-pointing shows a 7-day check page for security.

5. **What is counted when someone scans**
`08-microapps/qr/README.md` explains that Pro dynamic codes track scan totals by day, country, and device type. To protect user privacy, no IP addresses or user agents are saved, and any count under ten shows as `<10` in exports. **UNVERIFIED**: Static codes track zero scan data because they use no server.
