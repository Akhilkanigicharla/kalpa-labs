// GET /kits/pay/:kit/ : the kit's checkout page (Razorpay Standard Checkout). Logic and tests: _kits/pay-core.mjs.
import { payPage } from "./_kits/pay-core.mjs";
export default async (req, context) => payPage(String(context.params.kit || ""));
export const config = { path: ["/kits/pay/:kit", "/kits/pay/:kit/"], method: "GET" };
