# Assumptions

Every question I would have asked during the unattended run, the default
I took, and why. Stage 1 is v0.2 (the browser UI), stage 2 is v0.3
(customers and business, in depth).

## Working method

| Question | Choice | Why |
|---|---|---|
| The previous process used leaders, a documentalist and a security advisor. Do I keep the roles? | No. I worked alone and used subagents only as extra hands for UI chunks, each in its own git worktree, merged by me. | The task says the old process is information, not rules. Chunks 12 to 14 touch separate files, so building them in parallel saved time without risk to `main`. |
| Where does v0.3 get built while v0.2 is unfinished? | On a branch `v0.3` in a worktree (`.worktrees/v03`), merged into `main` once v0.2 is done. | The engine work of v0.3 does not depend on the UI; the UI work of v0.3 does, and waits for the merge. |
| Do I keep the specs, the atoms and the lexicon current? | Yes, lightly: one master spec for v0.3, one DRAFT atom per new rule the code links to, lexicon entries for every new term. No build plan, review register or decision log for v0.3. | They are what a later reader needs to understand the code; the rest of the old paperwork served the team process. |
| The atoms of v0.2 are marked by the team's sync steps. Do I run those? | No. I left the v0.2 atoms' statuses as they were. | Advancing statuses is the documentalist's judgement call, and nothing depends on it. |

## Stage 1: v0.2

Assumptions taken inside each chunk are in `EXPERIMENT_REPORT.md`, with
the chunk. The ones that cut across chunks:

| Question | Choice | Why |
|---|---|---|
| The speed labels: the design says "x1000", the formatter gave "x1,000". | "x1000", as the design handoffs say; "x10,000" unchanged. | The design set is the reference for on-screen text. |
| The state document has no `stopped` status and no speed target. Change the server? | No: the UI reads `GET /v1/games` for status and takes the target from frames and answers. | Chunk 11 is a UI chunk; the API was settled in wave 1. |
| Release-gate items that need the owner (G9, G10, G11, G13, H1, H2). | Not done, listed as such. | The task puts them out of scope. |

## Stage 2: v0.3

### Scope

| Question | Choice | Why |
|---|---|---|
| The roadmap lists the theme in bullets. How much detail goes in a spec first? | One master spec (`specs/versions/v0.3/master-spec.md`), written before the code and corrected where the code taught otherwise. | Enough to build from and to check against; the equations need to be written down once. |
| Must v0.1 scenarios keep playing identically? | Yes, to the bit: same state hashes and golden replays. Every addition is optional; the state encoding grows only for scenarios that use v0.3. | Saves and golden replays are the project's safety net; breaking them would make every later check meaningless. |
| "Several segments, each with its own patience": one satisfaction per segment, or per customer cohort? | One per segment. Newcomers from a push share the segment's satisfaction. | Cohorts multiply state and tuning for little teaching value now. |
| SLA credits, NPS surveys, a sales pipeline, free tiers, renewal warnings, recovery actions (apologies, credits)? | Out of v0.3. | SLA is v0.11's theme; the others are not in the roadmap's v0.3 section. |
| Topology: may segments reach different boxes? | No: every segment goes to the one server, which calls the one database. | Scaling out is v0.7. |

### Customers

| Question | Choice | Why |
|---|---|---|
| How fast does a bad episode mark customers? | It builds with its duration (`peak_build`, default 30 minutes): four bad minutes leave a small mark, an hour a deep one. | My first version marked customers fully after one bad minute; in play, a four-minute outage handled perfectly still lost a quarter of the customers. That teaches the wrong lesson. |
| Does a contract account ever leave mid-term? | Never; it decides at its renewal only. | It is the point of the contract segment: the consequence is delayed. |
| Is a renewal's probability shown to the author? | No; the hidden satisfaction figures are. | The probability follows from them, and a new document field for it was not worth it. |
| A contract segment's default acquisition. | `steady_rate` at its own default. | Contract accounts mostly arrive through offers; the game master sets the rate when it matters. |
| How does reputation act on growth? | Linearly: sign-ups are multiplied by it. | The simplest form that makes public complaints cost something. |

### Cash

| Question | Choice | Why |
|---|---|---|
| Customers who sign up on the 29th to the 31st under anniversary billing. | They pay on the 28th from then on; no one pays on the 29th to the 31st. | Every month has a 28th; it avoids month-length special cases. |
| Who gets refunds? | Customers of non-contract segments who leave unhappy; refunds are automatic, the player does not approve them. | A contract's money is settled by its terms; an approval step is a mechanic of its own. |
| Is usage "billed monthly" a new mechanic? | No: hosting was already metered and billed monthly; v0.3 adds the day it is paid. | The roadmap's item C22 is about when cash moves. |
| When can the company go bankrupt? | On any tick that books money, not only the 1st. | With payroll and invoices on their own days, the 1st is no longer the only dangerous day. |

### Signals, pushes, opportunities

| Question | Choice | Why |
|---|---|---|
| Where do signals live in the scenario file? | `customers.signals`, with `tickets`, `social`, `refunds`; each absent by default. | They describe how customers behave. |
| Do signal notices slow the game as alerts do? | No. The player can set alert rules on `tickets` and `social`. | Notices never change the speed in v0.1; a rule is the player's own choice. |
| Can a push or an added expense carry a free-text label? | No: a push is named by its event or offer, an added expense by its offer's title. | The catalogue has no free-text parameter type, and adding one for two labels was not worth it. |
| How are a push's sign-ups spread over time? | By the push's shape (ramp, plateau, decay), not weighted by the hour's activity. | Simpler, and a push that falls on a night then brings less, which is true to life. |
| Does the player see an offer's full terms before answering? | Yes: cost, requirements, effects with their parameters, and the objectives it attaches. | A decision the player cannot evaluate teaches nothing. |
| Can an offer attach any objective? | Any but a cash floor (`keep_cash_above`). | A cash floor is judged from the first tick; one born mid-game cannot honour that. |
| An offer the company cannot afford. | Accepting is refused (`requirements_not_met`); declining is allowed. | The refusal is the feedback. |
| Does the validator answer offers in its runs? | No: they expire. An offer or a conditional event that never happens in the idle run is a warning. | The validator plays no strategy; the game master checks offers on the author path. |
| A `when` condition that names a wrong observable. | Reported when the game is built (the validator's stage 4), not at stage 3. | Observables exist only once the game is built. |
| One random stream for a segment's renewals, or one per decision? | One per decision. | Otherwise a decision would depend on how many were drawn before it in the same tick. |

### Compatibility details

| Question | Choice | Why |
|---|---|---|
| New fields in the player view on v0.1 scenarios. | Absent, except a segment's `kind`, always present. | A segment always has a kind; the UI needs it without a special case. |
| The per-class flow outputs changed the encoding of the minute outputs. | Internal version raised to 2 for games with several classes; v0.1 games keep their bytes. | Required by the bit-identity rule above. |
| The second scenario's name and story. | `growing-pains`: the business of `first-server` a year later, with a launch week the server cannot serve. | It reuses a world the player knows and needs every new mechanic naturally. |
| A blind playtest of `growing-pains`? | Not run; a reference solution on the author path instead. | The playtester agent is costly and needs the UI-less sandbox set up by the owner's launcher. |
