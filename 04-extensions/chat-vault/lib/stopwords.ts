// English words that never describe a topic: the classic stop-word lists (NLTK's English list and the Snowball/Lucene
// lists, all BSD/Apache, re-typed here), everyday filler from chat replies, and the words every saved chat shares
// (assistant, user, conversation, the AI sites' names). Used by smart tags, auto-organise and related chats, so a group
// is never named "The Works" and a reason never reads "shares: works, the".
const CORE = `a about above across after afterwards again against ago all almost alone along already also although always am among
amongst an and another any anybody anyhow anyone anything anyway anyways anywhere are aren arent around as aside ask asked
asking at away back be became because become becomes becoming been before beforehand behind being below beside besides
best better between beyond both brief but by came can cannot cant certain certainly clearly come comes could couldn couldnt
did didn didnt do does doesn doesnt doing don done dont down during each either else elsewhere enough especially etc even
ever every everybody everyone everything everywhere exactly except far few fewer first five for former formerly forth four
from further furthermore get gets getting give given gives giving go goes going gone good got gotten great had hadn hadnt
has hasn hasnt have haven havent having he hed hell hello hence her here hereafter hereby herein heres hers herself hes hey
hi him himself his how however hows i id ie if ill im in indeed instead into is isn isnt it itd itll its itself ive just
keep keeps kept know known knows last later least less lets like liked likely little look looking looks lot lots made
mainly make makes making many may maybe me mean meanwhile might mine more moreover most mostly much must my myself namely
near nearly need needed needs neither never nevertheless new next nine no nobody non none nor not nothing now nowhere of off
often oh ok okay old on once one ones only onto or other others otherwise ought our ours ourselves out over overall own
part per perhaps please put quite rather really right said same saw say saying says second see seem seemed seeming seems
seen self selves sent seven several shall she shed shell shes should shouldn shouldnt show showed shown shows since six so
some somebody somehow someone something sometime sometimes somewhat somewhere soon sorry still such sure take taken takes
taking tell tells than thank thanks that thats the their theirs them themselves then thence there thereafter thereby
therefore therein theres thereupon these they theyd theyll theyre theyve thing things think thinks third this thorough
thoroughly those though three through throughout thru thus to together too took toward towards tried tries truly try
trying twice two under unless unlike unlikely until unto up upon us use used useful uses using usually various very via
vs want wanted wants was wasn wasnt way ways we wed well went were weren werent weve what whatever whats when whence
whenever where whereafter whereas whereby wherein wheres whereupon wherever whether which while whither who whoever whole
whom whos whose why will willing with within without won wont worked working works would wouldn wouldnt yes yet you
youd youll your youre yours yourself yourselves youve zero`;
const FILLER = `answer answers question questions example examples following based provide provided step steps here's it's i'm
you're don't can't let's that's there's what's isn't doesn't won't i've you've we're they're also however therefore
simple simply quick quickly basically actually generally typically usually likely possible possibly probably option
options approach approaches way ways help helps helpful hope note notes tip tips idea ideas thing stuff kind sort bit
yeah yep nope sure great nice awesome cool fine glad happy feel free let know below above following overview summary
here there today time times day days week weeks month months year years`;
/** Words every saved chat has because it is a chat, not because of its topic. */
const ROLE = `assistant assistants user users conversation conversations chat chats message messages reply replies response
responses prompt prompts sample samples demo ai bot chatbot chatgpt gpt claude gemini bard
deepseek grok perplexity copilot said`;

export const STOP_WORDS: ReadonlySet<string> = new Set(`${CORE} ${FILLER} ${ROLE}`.split(/\s+/).filter(Boolean).map((w) => w.replace(/'/g, "")));
/** True for a word that says nothing about what a chat is about. */
export const isFiller = (w: string) => STOP_WORDS.has(w.toLowerCase().replace(/['’]/g, "")) || w.length < 3 || /^\d+$/.test(w);
