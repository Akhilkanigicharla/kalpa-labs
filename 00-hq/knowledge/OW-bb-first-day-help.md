# OW-bb-first-day-help · BotBhai: five help answers for a shop owner's first day

_Agent: Kalpa · model qwen/qwen3.8-27b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-26T04:20:40Z · status: waits for the free editor (closer.py)_

**1. How customers reach the bot**
Customers find the bot on your website chat or via Telegram. They type a message, and the bot replies instantly. No app download needed. If they ask for a human, the bot flags it. Check the `botbhai-setup.md` file for the exact link setup. Keep the button visible on your homepage.

**2. How to change opening hours**
Log in to the BotBhai dashboard. Go to the Settings tab. Select Business Hours. Enter your new start and end times. Save changes. The bot updates immediately. It will tell customers you are closed if they message outside these hours. See `dashboard-guide.md` for the step-by-step click path.

**3. How to take over a chat yourself**
When a customer asks for a human, a notification appears in your dashboard. Click the chat bubble. Type your reply. The bot stops answering that specific customer until you end the chat. You can also end the chat manually. Refer to `handover-protocol.md` for the exact button location.

**4. How to stop reminders for one person**
Open the customer list in the dashboard. Find the specific customer. Click their profile. Toggle the Reminders switch to Off. The bot will no longer send them automated follow-ups. This setting is per-customer. See `customer-management.md` for the interface details.

**5. What happens when the internet is down**
If your shop internet fails, the bot cannot send or receive messages. Customers will see a "Service Unavailable" message. No data is lost. When internet returns, the bot resumes. It does not store messages offline. Check `offline-behavior.md` for the exact error text shown to users.
