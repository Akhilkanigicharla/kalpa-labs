// app/api/pinveil/[action]/route.ts: PinVeil routes for the Next.js App Router (server only).
// npm install @kalpalabs/pinveil-node      env: PINVEIL_SECRET_KEY (never NEXT_PUBLIC_…)
import { PinVeil } from "@kalpalabs/pinveil-node";
import { NextResponse } from "next/server";

const pv = new PinVeil(process.env.PINVEIL_SECRET_KEY as string);

// Replace with your auth (NextAuth, Clerk, …). The user id must come from the server-side session.
async function currentUser(): Promise<string | null> { return null; }

export async function POST(req: Request, { params }: { params: Promise<{ action: string }> }) {
  const { action } = await params;
  const user = await currentUser();
  if (!user) return NextResponse.json({ error: "Log in first." }, { status: 401 });
  if (action === "session") {
    const s = await pv.sessions.create({ user, mode: "shuffle" });
    return NextResponse.json({ session: s.session, token: s.token, pairUrl: s.pair_url });
  }
  if (action === "result") {
    const { session } = await req.json();
    const v = await pv.verify(String(session)); // the only answer to trust
    return NextResponse.json({ ok: v.result === "match" && v.user === user, result: v.result });
  }
  return NextResponse.json({ error: "Not found" }, { status: 404 });
}
