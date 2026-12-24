# Antigravity on Akhil's laptop: about 10 minutes, nothing to install

1. In Chrome, open **antigravity.google.com** and sign in with your own Gmail, the one you use for Kalpa Labs. Use one account only.
2. Read Google's terms on the first screen. Accepting them is your choice. If it asks what work you do, pick **Software Engineering**.
   If it offers to import a setup or connect apps like Gmail or Drive, skip it.
3. Open **Settings** and turn **Enable Telemetry** off, so Google doesn't train on our work. Look under Account, or Data & privacy.
   If you can't find it, stop here and send Claude a photo of the Settings page.
4. Next to **Projects**, make a new project called **Kalpa**. Choose GitHub, and on GitHub's page pick **Only select
   repositories**, then **kalpa-labs**. If GitHub offers only "all repositories", or Antigravity still says "Not connected"
   afterwards, stop and tell Claude.
5. Leave **Network secrets** and **Environment variables** empty.
6. Paste this and press Enter. You can then close the laptop.

```
Read AGENTS.md and 00-hq/crew/README.md, then do the next Antigravity job exactly as written there.
```

7. When it says it's done, tell Claude "Antigravity is done". Claude checks the work before anything is merged.

To stop using it: GitHub > Settings > Applications > Installed GitHub Apps > Antigravity for GitHub > Uninstall.
