// Daily targets. Pure functions, no I/O, so every number on screen can be unit-tested.
// Energy: Mifflin-St Jeor (1990), the equation the Academy of Nutrition and Dietetics rates most accurate.
// BMI bands: Asian cut-offs used in India (overweight >= 23, obese >= 25; WHO expert consultation 2004,
// Misra et al. 2009 consensus) instead of the Western 25 / 30.
// Safety: no weight-loss target for under-18s or pregnancy/breastfeeding; never below 1,200 kcal (women)
// or 1,500 kcal (men); a loss deficit is capped at 20% of maintenance (about 0.5 kg a week).

export const ACTIVITY = { sedentary: 1.2, light: 1.375, moderate: 1.55, active: 1.725 };
export const GOALS = ['lose', 'maintain', 'gain'];
const FLOOR = { female: 1200, male: 1500 };

/** Check and clean a profile from the form. Returns { ok, profile } or { ok:false, errors:{field: message key} }. */
export function validateProfile(raw = {}) {
  const errors = {};
  const num = (v) => (typeof v === 'number' ? v : Number(String(v ?? '').trim().replace(',', '.')));
  const age = Math.round(num(raw.age));
  const heightCm = num(raw.heightCm);
  const weightKg = num(raw.weightKg);
  const sex = raw.sex === 'male' ? 'male' : raw.sex === 'female' ? 'female' : null;
  if (!Number.isFinite(age) || age < 13 || age > 100) errors.age = 'err_age';
  if (!Number.isFinite(heightCm) || heightCm < 120 || heightCm > 230) errors.heightCm = 'err_height';
  if (!Number.isFinite(weightKg) || weightKg < 30 || weightKg > 250) errors.weightKg = 'err_weight';
  if (!sex) errors.sex = 'err_sex';
  const activity = ACTIVITY[raw.activity] ? raw.activity : 'light';
  const goal = GOALS.includes(raw.goal) ? raw.goal : 'maintain';
  if (Object.keys(errors).length) return { ok: false, errors };
  return { ok: true, profile: { age, heightCm: round1(heightCm), weightKg: round1(weightKg), sex, activity, goal,
    pregnant: !!raw.pregnant && sex === 'female', glp1: !!raw.glp1 } };
}

export function bmr({ sex, weightKg, heightCm, age }) {
  return 10 * weightKg + 6.25 * heightCm - 5 * age + (sex === 'male' ? 5 : -161);
}

export function bmi({ weightKg, heightCm }) {
  const m = heightCm / 100;
  return round1(weightKg / (m * m));
}

/** Asian BMI band key: under, healthy, over, obese. */
export function bmiBand(value) {
  if (value < 18.5) return 'under';
  if (value < 23) return 'healthy';
  if (value < 25) return 'over';
  return 'obese';
}

/** Daily targets: kcal, protein, carbs, fat, fibre (grams) and notes (message keys) explaining any safety limit. */
export function targets(profile) {
  const notes = [];
  const base = bmr(profile);
  const maintain = base * (ACTIVITY[profile.activity] || ACTIVITY.light);
  let goal = profile.goal;
  if (goal === 'lose' && (profile.age < 18 || profile.pregnant)) { goal = 'maintain'; notes.push(profile.pregnant ? 'note_pregnant' : 'note_minor'); }
  let kcal = maintain;
  if (goal === 'lose') kcal = maintain - Math.min(500, maintain * 0.2);
  if (goal === 'gain') kcal = maintain + 300;
  if (profile.pregnant) notes.push('note_doctor');
  const floor = FLOOR[profile.sex];
  if (kcal < floor) { kcal = floor; notes.push('note_floor'); }
  kcal = Math.round(kcal / 10) * 10;

  // Protein per kg of a reference weight: actual weight, or the weight at BMI 25 when BMI is over 30,
  // so very heavy users don't get an impossible target. ICMR-NIN 2020 RDA is 0.83 g/kg; we use 1.0 for
  // general use, 1.2 while losing, 1.4 on GLP-1 medicines (muscle loss risk on low intake).
  const h = profile.heightCm / 100;
  const refKg = bmi(profile) > 30 ? 25 * h * h : profile.weightKg;
  const perKg = profile.glp1 ? 1.4 : goal === 'lose' ? 1.2 : 1.0;
  const protein = Math.round(refKg * perKg);
  const fat = Math.round((kcal * 0.28) / 9);
  const carbs = Math.max(0, Math.round((kcal - protein * 4 - fat * 9) / 4));
  const fibre = Math.round((kcal / 1000) * 14); // 14 g per 1,000 kcal (US DGA); ICMR suggests ~ 30 g/2,000 kcal
  return { kcal, protein, carbs, fat, fibre, maintain: Math.round(maintain), bmr: Math.round(base), goal, notes };
}

function round1(n) { return Math.round(n * 10) / 10; }
