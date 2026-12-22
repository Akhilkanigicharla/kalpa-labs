// Maps the platform's `sdk` imports to the in-memory mock while the tests run.
const MOCK = new URL('./sdk-mock.mjs', import.meta.url).href;
export async function resolve(spec, ctx, next) {
  if (spec === 'sdk' || spec.startsWith('sdk/')) return { url: MOCK, shortCircuit: true };
  return next(spec, ctx);
}
