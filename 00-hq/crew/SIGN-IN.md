# Antigravity as our reviewer: about 10 minutes on Akhil's laptop, nothing to install

1. In Chrome, open **antigravity.google.com** and sign in with your own Gmail, the one you use for Kalpa Labs. Use one account only.
2. Read Google's terms on the first screen. Accepting them is your choice. If it offers to import a setup or connect apps like Gmail
   or Drive, skip it.
3. Open **Settings** and turn **Enable Telemetry** off, so Google doesn't train on our work. Look under Account, or Data & privacy.
   If you can't find it, stop and send Claude a photo of the Settings page.
4. Next to **Projects**, make a new project called **Kalpa reviews**. Choose GitHub, and on GitHub's page pick **Only select
   repositories**, then **kalpa-reviews** (the private one that holds only review packs, not kalpa-labs). If GitHub offers only
   "all repositories", or Antigravity still says "Not connected" afterwards, stop and tell Claude.
5. Leave **Network secrets** and **Environment variables** empty.
6. Open **Settings > Usage** and note the weekly figure. Then paste this and press Enter. You can close the laptop.

```
Read REVIEWER.md. For every file in the folder "in" that has no answer with the same name in "out", do that review and save your JSON answer as out/<same name>.json. Change nothing else. Commit and push.
```

7. When it's done, tell Claude the weekly figure again. That shows how many reviews a free week holds.

To stop using it: GitHub > Settings > Applications > Installed GitHub Apps > Antigravity for GitHub > Uninstall.
