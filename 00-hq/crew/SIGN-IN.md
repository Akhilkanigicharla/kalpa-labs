# Antigravity as our reviewer: about 10 minutes on Akhil's laptop, nothing to install

1. In Chrome, open **antigravity.google.com** and sign in with your own Gmail, the one you use for Kalpa Labs. Use one account only.
2. Read Google's terms on the first screen. Accepting them is your choice. If it offers to import a setup or connect apps like Gmail
   or Drive, skip it.
3. Open **Settings**, then **Account**, and turn **Enable Telemetry** off, so Google doesn't train on our work. Google's docs name that
   place for the desktop app and don't say where it is on the web, so if it isn't there, stop and tell Claude.
4. Press the new project button next to **Projects**, then **Add Resource**, then **GitHub**. If GitHub asks which repositories, choose
   **Only select repositories**, then **kalpa-reviews** (the private one that holds only review packs, never kalpa-labs). If it gives no
   such choice, don't approve; tell Claude. Name the project **Kalpa reviews** and press **Create**.
5. Leave **Network secrets** and **Environment variables** empty.
6. Open **Settings > Usage** and note the weekly figure. Then paste this and press Enter. You can close the laptop.

```
Read REVIEWER.md. For every file in the folder "in" that has no answer with the same name in "out", do that review and save your JSON answer as out/<same name>.json. Change nothing else. Commit and push to main.
```

7. If it finishes without sending the answer, press **Commit**, then **Push**, in the review panel. Tell Claude the weekly figure again. That shows how many reviews a free week holds.

To stop using it: GitHub > Settings > Applications > Installed GitHub Apps > Antigravity for GitHub > Uninstall.
