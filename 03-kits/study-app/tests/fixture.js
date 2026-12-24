// A small exam in the same shape as the built kit files (exams/<id>.json): 3 subjects, marks, one word-list topic.
export function exam() {
  const subjects = [
    { en: 'Quantitative Aptitude', te: 'పరిమాణాత్మక సామర్థ్యం', p: 0, m: 100 },
    { en: 'General Awareness', te: 'సాధారణ అవగాహన', p: 0, m: 50 },
    { en: 'English Language', te: 'ఆంగ్ల భాష', p: 1, m: 50 },
  ];
  const topics = [];
  const add = (sub, en) => topics.push({ id: 't' + (topics.length + 1).toString(16).padStart(10, '0'), n: topics.length + 1, sub, en });
  ['Percentages', 'Ratio and proportion', 'Time and work', 'Time, speed and distance', 'Profit and loss', 'Simple interest'].forEach((x) => add(0, x));
  ['History of India', 'Indian polity', 'Geography'].forEach((x) => add(1, x));
  ['Reading comprehension', 'Vocabulary: synonyms and antonyms', 'Idioms and phrases', 'Error spotting'].forEach((x) => add(2, x));
  return { id: 'test-exam', short: 'Test', name: 'Test exam', name_te: 'పరీక్ష', subjects, topics, dates: [], papers: [{ en: 'P1' }, { en: 'P2' }] };
}

export const ids = (e, sub) => e.topics.filter((t) => sub === undefined || t.sub === sub).map((t) => t.id);
