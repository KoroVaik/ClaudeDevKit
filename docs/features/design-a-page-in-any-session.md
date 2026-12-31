# Design a page in any session

Epic: [Check and design screens in the browser](../epics/check-and-design-screens-in-the-browser.md)

## Purpose
You ask for a page or a mockup in any session, with or without a project, and get a designer that starts from what the page is for, has its own
opinion and catches obvious flaws itself. Why: owner, 2026-12-30: «це не обов'язково має бути якийсь повноцінний проєкт»; «втупу виконувати мої
прохання, це, ти як модель, 3-річної давнини».

## Rules
### The page starts from its purpose
Before drawing, the session writes down who opens the page, when, and the questions it must answer, and takes the real data. It asks you only what it cannot
find. A page it finds weak is redrawn first; what is still weak after two redraws (and one short fix of trifles) is named under the picture.

### Every part is checked before you see it
The judge goes over every part of the picture: one that does not say what it shows, can be taken for something else, is not needed, or is cut at the edge is fixed first, unless you agreed to it. Your silence about it is no
agreement. A part added after the judge's look sends the page to a new judge. Why: in the first two rounds you found an arrow, a cut photo and an unclear chart yourself.

### Different things look different
Groups of different meaning are told apart at first glance by form or surface, not by a heading alone. Why: owner, 2026-12-31: «незрозуміло до одна гріда
кінчається а інша починається».

### Several variants first, then one picture per answer
The first show is 2-3 variants that differ in idea, each its own picture, with advice which to take. After that each answer of yours gets one picture
with all your remarks handled. Why: owner, 2026-12-30: «щоб декілька варіантів завжди давалось для початкового макапа. А якщо вже просяться правки, то буде
даватися тільки вже один варіант із найкращою правкою.»

### A remark on the idea redraws the page
The session looks for the cause of your remarks; when it is the idea of the page, the page is redrawn, not patched.

### Nothing but the design reaches the chat
One helper draws, another, fresh one judges; their work is not told. An empty or broken state of the page comes only when it needs your decision. You agree
twice: to the idea and to the finished page. Why: owner, 2026-12-30: «щоб мені не висиралось купу сміття в переписці і купу скріншотів, щоб поступово все
розроблялось».

### Known products as examples
Before new variants the designer looks at similar pages of known products in OpenUI (free account, 100 calls a day, your sign-in) and draws its own. It copies
and keeps none of them: their terms allow study and forbid collecting screens for training. Without OpenUI it goes on.
Other libraries seen on 2026-12-30: Lazyweb (free, phone apps and marketing pages, 2,000 calls a day), Mobbin (agents only from the paid plan, $10 a month).
What it found is kept as a list (number, product, kind of page, what is good) with no pictures, and is looked at before a new search, so fewer calls are spent. Why: owner, 2026-12-30: «хай воно так і працює».

### It learns from your choices
What you prefer or refuse is kept in one private file for all pages, in the designer's own words.

### Projects with their own design skill
Where web-kit or unity-kit is enabled, their design skill still draws the project's screens ([Design a screen](design-a-screen.md)).

## Acceptance criteria
- You write «намалюй сторінку ...» in a session with no project: you get 2-3 numbered pictures, the advised one and one question.
- You write «накидай швидко ...»: you get two variants with the assumption told in one line.
- You make three remarks in one message: you get one picture with all three handled.
- You say that the page itself is wrong: the next picture is built differently, not recoloured.

## Built in
- `plugins/design-kit/skills/design-page`
- `plugins/design-kit/agents/page-drawer.md`
- `plugins/design-kit/agents/page-judge.md`
