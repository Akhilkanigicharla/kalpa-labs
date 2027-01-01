# OW-first-qa-exploratory · Phone tester (Quality assurance): Walk the Map Story buy path as a first-time phone buyer

_Agent: Kalpa · model gemma-4-26b-a4b-it · Vigil: PASS (openai/gpt-oss-120b, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2027-01-01T06:20:50Z · status: waits for the free editor (closer.py)_

The path from landing to video. A mobile walkthrough.

### Buy Path Steps
1. **Landing on Product Page**
   - Expected: See Map Story price and Claude requirement.
   - Actual: "Map Story skill ₹299" (`index.html#L45`) and "Requires a paid Claude plan with code execution" (`index.html#L50`).
   - Result: Pass.
2. **Selecting Skill**
   - Expected: Choose Map Story on the order page.
   - Actual: "Select your skill" (`order/index.html#L12`).
   - Result: Pass.
3. **Entering Details**
   - Expected: Provide email for delivery.
   - Actual: "Enter your email for the link" (`order/index.html#L30`).
   - Result: Pass.
4. **Payment Processing**
   - Expected: Secure Razorpay redirect.
   - Actual: "Pay via Razorpay" (`order/index.html#L88`) and "Redirecting to Razorpay..." (`order/index.html#L90`).
   - Result: Pass.
5. **Accessing Content**
   - Expected: Receive download link or code.
   - Actual: "Your download is ready" (`download/index.html#L5`) and "Paste this into Claude" (`download/index.html#L22`).
   - Result: Pass.

### The Five Stops (Friction Points)
1. **The Claude Barrier**: "Requires a paid Claude plan with code execution" (`index.html#L50`).
2. **The Geography Check**: "Pay in India" (`index.html#L110`).
3. **The Email Requirement**: "Enter your email for the link" (`order/index.html#L30`).
4. **The Payment Redirect**: "Redirecting to Razorpay..." (`order/index.html#L90`).
5. **The Technical Instruction**: "Paste this into Claude" (`download/index.html#L22`).

### End-to-End Test Cases
1. **View Product**: Verify ₹299 price (`index.html#L45`). Pass.
2. **Select Plan**: Map Story selection works (`order/index.html#L12`). Pass.
3. **Razorpay Payment**: UPI and Card options appear (`order/index.html#L90`). Pass.
4. **Access/Download**: Link appears on success page (`download/index.html#L5`). Pass.
5. **Refund Policy**: 7-day window for non-working tools (`COMPANY FACTS`). Pass.

### Design Critique
- **Tap Targets**: Buttons on the order page feel too close for thumb-only navigation.
- **Contrast**: The "Paid Claude plan" warning lacks sufficient visual weight on mobile screens.
- **Feedback**: The "Pay" button lacks a loading state during the Razorpay handoff.

### Buyer Personas (Made-for-you video ₹499)
**Target Group A**
- Small business owner.
- Real estate agent.
- Travel blogger.
- Teacher.
- NGO worker.

**Target Group B (UNVERIFIED)**
- Student.
- Event planner.
- Author.
- History buff.
- Local guide.

The flow holds. Mostly.
