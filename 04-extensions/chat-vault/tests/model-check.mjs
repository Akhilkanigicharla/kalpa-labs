// CI only (GitHub runner, which can reach Hugging Face): checks that the meaning-search model and the settings the
// extension uses give sensible results: 384 numbers per message, normalised, and "speed up my database" closer to a
// Postgres index chat than to a cake recipe.
import { pipeline } from "@huggingface/transformers";
const ext = await pipeline("feature-extraction", "Xenova/all-MiniLM-L6-v2", { dtype: "q8" });
const texts = ["how do I speed up my database", "Postgres index slow query. Add an index on the column you filter by.", "Chocolate cake recipe. Bake at 180 degrees."];
const out = await ext(texts, { pooling: "mean", normalize: true });
const dim = out.dims.at(-1);
const v = texts.map((_, i) => out.data.slice(i * dim, (i + 1) * dim));
const dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0);
const norm = Math.sqrt(dot(v[0], v[0]));
const near = dot(v[0], v[1]), far = dot(v[0], v[2]);
console.log({ dim, norm: norm.toFixed(3), near: near.toFixed(3), far: far.toFixed(3) });
if (dim !== 384 || Math.abs(norm - 1) > 0.01 || !(near > far + 0.1)) { console.error("MODEL CHECK FAILED"); process.exit(1); }
console.log("model check passed");
