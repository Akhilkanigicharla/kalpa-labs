// PinVeil dashboard passkeys (WebAuthn) through @simplewebauthn/server 14.2.1 (MIT). This file is the only place the
// library is touched, so tests can swap these four functions for fakes through `deps.webauthn` (see the tests' notes).
// Passkeys are discoverable (sign in without typing a name), user verification is required (face, finger or device PIN),
// and no attestation is asked for (we don't need to know the maker of the device).
import { generateRegistrationOptions, verifyRegistrationResponse, generateAuthenticationOptions, verifyAuthenticationResponse } from "@simplewebauthn/server";

export const webauthn = { generateRegistrationOptions, verifyRegistrationResponse, generateAuthenticationOptions, verifyAuthenticationResponse };

// The relying party is the site the dashboard is served from: its host is the RP ID, its origin the expected origin.
export function rpFor(req) {
  const u = new URL(req.url);
  return { rpID: u.hostname, origin: u.origin, rpName: "PinVeil" };
}

export function registrationOptions(lib, rp, { userName, userID, exclude }) {
  return lib.generateRegistrationOptions({
    rpName: rp.rpName, rpID: rp.rpID, userName, userID, attestationType: "none", timeout: 300_000,
    excludeCredentials: exclude.map((c) => ({ id: c.id, transports: c.transports })),
    authenticatorSelection: { residentKey: "required", userVerification: "required" },
  });
}

export async function checkRegistration(lib, rp, response, challenge) {
  const r = await lib.verifyRegistrationResponse({ response, expectedChallenge: challenge, expectedOrigin: rp.origin,
    expectedRPID: rp.rpID, requireUserVerification: true });
  if (!r.verified || !r.registrationInfo) return null;
  const c = r.registrationInfo.credential;
  return { id: c.id, publicKey: Buffer.from(c.publicKey).toString("base64url"), counter: c.counter || 0, transports: c.transports || [] };
}

export const authenticationOptions = (lib, rp) =>
  lib.generateAuthenticationOptions({ rpID: rp.rpID, userVerification: "required", timeout: 300_000 });

export async function checkAuthentication(lib, rp, response, challenge, cred) {
  const r = await lib.verifyAuthenticationResponse({ response, expectedChallenge: challenge, expectedOrigin: rp.origin,
    expectedRPID: rp.rpID, requireUserVerification: true,
    credential: { id: cred.id, publicKey: new Uint8Array(Buffer.from(cred.publicKey, "base64url")), counter: cred.counter, transports: cred.transports } });
  return r.verified ? r.authenticationInfo.newCounter : null;
}
