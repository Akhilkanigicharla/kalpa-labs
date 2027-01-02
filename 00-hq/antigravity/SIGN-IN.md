# The one sign-in, on Akhil's laptop (about 15 minutes)

Do this after Claude says "Antigravity's worker is on the server". Use the Gmail that has the Google plan (the same one you use for Claude),
and only that one.

**A. Your plan and your privacy switch**
1. Done: your plan is Google AI Pro (5 TB), read from your picture of 31 December.
2. Open https://antigravity.google.com, sign in, then **Settings** > **Usage**. If you see **Enable AI credit overages**, keep it off. If it isn't there, tell
   Claude: Google offers it only on paid plans, so yours may still be a trial, which gives less.
3. In **Settings** > **Account**, turn **Enable Telemetry** off. It is saved with your account, so it counts on the server too. If it isn't there,
   go on; step 9 has a second way.

**B. Sign in on the server**
4. Press the Windows key, type **PowerShell**, press Enter.
5. Paste this, change **SERVER** at the end to your small server's address (Claude gives it to you in your chat; it isn't written here because this page is public), and press Enter. It uses the server key you downloaded from Oracle on 4 December. If it asks "Are you sure you want to continue", type **yes**.
```
ssh -i (Get-ChildItem $HOME\Downloads\ssh-key*.key | Sort-Object LastWriteTime | Select-Object -Last 1).FullName ubuntu@SERVER
```
6. The line should now start with **ubuntu@**. If it says "Permission denied", close it and tell Claude; don't send anyone the key.
7. Paste `sudo kalpa-agy signin` and press Enter. It shows a long link that starts with **https://accounts.google.com** or **https://antigravity.google**.
   If it starts with anything else, stop.
8. Open that link in Chrome, pick the same Gmail, read Google's terms (accepting is your choice), and copy the code it shows. Paste the code into the
   black window, press Enter. Send that code to nobody, not even Claude.
9. Paste `sudo kalpa-agy status` and press Enter. **"state": "open"** means it works. Then type `exit`.
   If step 3 didn't show the switch, paste `sudo kalpa-agy settings` first, type `/settings`, turn **Enable Telemetry** off, and leave with Ctrl + C twice.
10. Write **Antigravity is signed in** to Claude. Claude runs one tiny test and then one real job, and shows you the draft.

To stop it any time: https://myaccount.google.com/connections, choose Antigravity, remove access. Or tell Claude to switch it off.
