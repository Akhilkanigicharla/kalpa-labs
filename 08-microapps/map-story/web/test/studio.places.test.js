// Places in the studio: villages from the big list, names that can't be found, namesakes, and the story's own title.
import test from "node:test";
import assert from "node:assert/strict";
import { open, until } from "./studio-page.js";

// Rows as places_build.py writes them: [name, lat, lng, country, region, score, local name, matched name?].
const VILLAGES = [["Hampi", 15.3358, 76.461, "IN", "Karnataka", 2, ""], ["Gokarna", 14.544, 74.3184, "IN", "Karnataka", 4, ""], ["Gokarna", 27.7263, 85.3759, "NP", "Bagamati Province", 4, ""],
  ["Manali", 13.1811, 80.2694, "IN", "Tamil Nadu", 9.9, ""], ["Manali", 32.2455, 77.1873, "IN", "Himachal Pradesh", 9.1, ""],
  ["Majuli Island", 26.95, 94.2, "", "island", 5, "", "Majuli"]];
const issues = (p) => [...p.$("ms-issues").children].map((li) => li.textContent);
const typeStory = (p, words) => { p.click(p.$("g-text")); p.$("d-text-box").value = words; p.click(p.$("d-text-go")); };

test("villages: a typed trip finds them by itself, takes its own name, and one undo takes the whole trip back", async () => {
  const p = open({ places: VILLAGES });
  await p.ready();
  p.$("d-start").close();
  const before = p.scenes(), title = p.$("g-title").value;
  typeStory(p, "Hyderabad -> Hampi: The ruins.\nHampi -> Gokarna: The beach.");
  assert.equal(p.$("g-title").value, "Hyderabad to Gokarna");
  assert.equal(p.$("g-credit").value, "", "the sample's sources go with its words");
  assert.ok(issues(p).some((t) => /Looking for "Hampi"/.test(t)));
  await until(() => !issues(p).some((t) => /Looking|find/.test(t)));
  assert.equal(issues(p).filter((t) => /Gokarna/.test(t)).length, 0, "the Gokarna near Hampi was taken, the one in Nepal is far off");
  p.click(p.$("ms-export-open"));
  assert.equal(p.$("x-name").value, "Hyderabad to Gokarna");
  p.type(p.$("x-name"), "Our winter trip");
  assert.equal(p.$("g-title").value, "Our winter trip");
  p.$("d-export").close();
  typeStory(p, "India: One line.");
  assert.equal(p.$("g-title").value, "Our winter trip", "a name the buyer typed stays");
  for (let i = 0; i < 6 && p.$("g-title").value !== title; i++) p.click(p.$("ms-undo"));
  assert.equal(p.$("g-title").value, title);
  assert.equal(p.scenes(), before);
});

test("a name we can't find is listed once, in plain words, with the closest ones to tap", async () => {
  const p = open({ places: VILLAGES });
  await p.ready();
  p.$("d-start").close();
  typeStory(p, "Hyderabad -> Hampy: One.\nHampy -> Gokarna: Two.");
  await until(() => issues(p).some((t) => /Did you mean/.test(t)));
  const all = issues(p).filter((t) => /Hampy/.test(t));
  assert.equal(all.length, 1);
  assert.match(all[0], /^Scenes 1, 2: We can't find "Hampy"\. Did you mean:Hampi, Karnataka, India/);
  assert.doesNotMatch(issues(p).join(" "), /[{}[\]]|fit"/);
  p.click([...p.$("ms-issues").querySelectorAll("button")].find((b) => /^Hampi/.test(b.textContent)));
  await until(() => !issues(p).some((t) => /find|Looking/.test(t)));
  assert.match(p.$("ms-timeline").textContent + p.$("f-view").value, /One/);
});

test("two places with one name: the one we took is said, the other is a tap away, and a comma picks it", async () => {
  const p = open({ places: VILLAGES });
  await p.ready();
  p.$("d-start").close();
  typeStory(p, "Manali: Snow.");
  await until(() => issues(p).some((t) => /"Manali": Tamil Nadu, India\. Did you mean another/.test(t)));
  p.click([...p.$("ms-issues").querySelectorAll("button")].find((b) => /Himachal/.test(b.textContent)));
  assert.equal(issues(p).filter((t) => /Manali/.test(t)).length, 0);
  typeStory(p, "Manali, Himachal Pradesh: Snow.\nMajuli: The river island.");
  await until(() => !issues(p).some((t) => /Manali|Majuli|Looking/.test(t)));
});
