"""Rebuilds index.html for the portfolio.

Usage:  python build.py            (rewrites index.html next to this script)
        python build.py a.html b.html   (also writes the page to other paths)

All text, diagrams and decision tables are defined in this file. The embedded
font and photo are carried over from the existing index.html, so keep that
file in place when you run this.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
old_path = os.path.join(HERE, "index.html")
out_paths = sys.argv[1:] or [old_path]
old = open(old_path, encoding="utf-8").read()
FONT = re.search(r'url\((data:[^)]+)\) format\("woff"\)', old).group(1)
PHOTO = re.search(r'<img src="(data:image/[^"]+)"', old).group(1)
CV = "Nitin_Kumar_Resume.pdf"


# ---------- diagram helpers ----------
def n(title, sub="", cls=""):
    s = f"<small>{sub}</small>" if sub else ""
    return f'<div class="n {cls}"><b>{title}</b>{s}</div>'


def ar(label=""):
    l = f' data-l="{label}"' if label else ""
    return f'<i class="ar"{l}></i>'


def grp(*nodes, cap=""):
    c = f'<span class="cap">{cap}</span>' if cap else ""
    return f'<div class="grp">{c}{"".join(nodes)}</div>'


def flow(*parts):
    return '<div class="flow">' + "".join(parts) + "</div>"


def fig(no, cap, *body):
    return (f'<figure class="dg"><figcaption><span>Fig {no}</span>{cap}</figcaption>'
            + "".join(body) + "</figure>")


def adr(rows):
    h = ('<div class="adr"><div class="r h"><div>Decision</div><div>Instead of</div>'
         '<div>Why</div></div>')
    for d, i, w in rows:
        h += f'<div class="r"><div class="d">{d}</div><div class="i">{i}</div><div class="w">{w}</div></div>'
    return h + "</div>"


def nums(items):
    return '<dl class="nums">' + "".join(
        f"<div><dt>{v}</dt><dd>{l}</dd></div>" for v, l in items) + "</dl>"


def stack(items):
    return '<p class="stack"><span>Built with</span>' + " · ".join(items) + "</p>"


def system(no, sid, title, meta, problem, figs, decisions, numbers, tech, caveat=""):
    c = f'<p class="open"><span>Not measured yet</span>{caveat}</p>' if caveat else ""
    return f'''
<section class="sys" id="{sid}">
  <header class="sh"><span class="no">{no}</span><div><h2>{title}</h2><p class="meta">{meta}</p></div></header>
  <p class="problem">{problem}</p>
  {"".join(figs)}
  <h3>Decisions</h3>
  {adr(decisions)}
  {nums(numbers)}
  {c}
  {stack(tech)}
</section>'''


# ---------- content ----------
S = []

S.append(system(
    "01", "extraction", "Getting a member's EPFO data",
    "FinRight · in production · built from scratch",
    "A PF report needs the member's passbook and service history. Both sit behind the member's own EPFO login, "
    "with a captcha and a one-time code in the way.",
    [fig("1.1", "Two routes into one report pipeline",
         flow(
             n("Member", "signs in to EPFO", "hu"),
             ar(),
             grp(n("A · Built-in scraper", "Playwright, run as a queued job on our workers"),
                 n("B · Chrome extension", "runs in the member's own signed-in Chrome; used when A can't produce the report"),
                 cap="extraction"),
             ar(),
             n("Processing queue", "BullMQ and RabbitMQ workers, with retries"),
             ar(),
             n("Readiness check", "passbook · passbook + Advance report · Advance report only"),
             ar(),
             n("Rule engine", "section 02"),
         ))],
    [
        ("Two routes to the data",
         "The built-in scraper alone",
         "Some members can't get a report through the built-in scraper. The extension is the second route, so they still get their report within 24 hours."),
        ("The second route runs inside the member's own Chrome",
         "More server-side attempts on the same login",
         "The member is already signed in there. Password, captcha and one-time code stay in their browser and never pass through our servers."),
        ("The member's machine does the browsing",
         "One server browser per member on EC2",
         "Cost and scale. There is no extra browser capacity to pay for as volume grows."),
        ("Extraction runs as queued jobs",
         "Fetching inside the web request",
         "Portal fetches are slow and fail. A queued job can retry without the member waiting on an open request."),
        ("Both routes end in the same readiness check",
         "Separate report logic for each source",
         "The report is built from whatever data is present. If the raw data is incomplete the check returns an error status, not a partial report."),
    ],
    [("100K+", "users across the platforms"), ("~300", "leads a day"), ("24 h", "report target on route B"), ("3", "data paths into a report")],
    ["Chrome extension", "Playwright", "Node.js", "BullMQ", "RabbitMQ", "MongoDB", "AWS"],
))

S.append(system(
    "02", "rules", "Finding what will block a claim",
    "FinRight · EPFO Rule Engine · in production",
    "Before anything is filed, tell the member what will block the claim, how serious each problem is, "
    "how much money it touches and what to fix first.",
    [fig("2.1", "Record in, coded issues out",
         flow(
             grp(n("EPFO passbook", "contributions, interest, balances, transfers", "ext"),
                 n("Advance report", "service history, exit dates, KYC", "ext"), cap="inputs"),
             ar(),
             n("Load + readiness", "a check with missing data reports “Not evaluated”"),
             ar(),
             n("9 rule groups", "one module each"),
             ar(),
             n("Coded issues", "code · severity · company · amount"),
             ar(),
             n("Issue report", "grouped into Plan of Action tasks"),
         ),
         '<p class="chips"><span>Rule groups</span>employment and UAN · withdrawability · exit date · service overlap · KYC · contributions · interest · pension (EPS) · transfers</p>'),
     fig("2.2", "A second evaluator checks the first",
         flow(
             n("Rule catalogue", "independent list of what should fire"),
             ar(),
             n("Compare", "expected against what actually fired"),
             ar(),
             n("Differences logged", "a missed rule shows up here"),
         ))],
    [
        ("Rules only. Zero LLM calls",
         "A model reading the passbook",
         "The same record has to give the same answer every time, and every finding has to trace back to one rule and one code."),
        ("A check that can't run says “Not evaluated”",
         "Treating missing data as a pass",
         "A silent pass reads as a clean account."),
        ("One module per rule group",
         "One large rules file",
         "An EPFO policy change touches one file."),
        ("A second, independent evaluator",
         "Trusting the engine's own output",
         "A separate catalogue says what should have fired. Differences are logged, so a missed rule is visible."),
        ("Pension eligibility may return “undetermined”",
         "A best-guess answer",
         "It is the largest rule file. When the record doesn't settle the question, it says so. International workers and similar profiles go to an expert."),
        ("Every issue is structured: code, severity, company, amount",
         "Free-text findings",
         "The Plan of Action groups issues by code and attaches template tasks per code. That only works on structured output."),
    ],
    [("43", "issue codes"), ("9", "rule groups"), ("0", "LLM calls"), ("~6,800", "lines: rules, helpers, catalogue")],
    ["Node.js", "Express", "MongoDB", "Jest"],
    "Accuracy against hand-checked cases.",
))

S.append(system(
    "03", "claims", "Filing claims and transfers on the EPFO portal",
    "FinRight · Chrome extension + browser agents · in production · built from scratch",
    "File PF withdrawals and transfers for the member on the EPFO member portal: check KYC and bank details, "
    "fill the right form, collect the one-time codes, submit, and save the receipt.",
    [fig("3.1", "One run, two places it can happen",
         flow(
             grp(n("Customer path", "Chrome extension in the member's own Chrome", "hu"),
                 n("Staff path", "laptop app with a visible Playwright browser: pause, resume, take over", "hu"),
                 cap="where it runs"),
             ar(),
             n("Screen loop", "read the screen, recognise it, do that screen's step, repeat"),
             ar(),
             n("Submit", "the rules decide when, with the member's own code"),
             ar(),
             n("Proof of filing", "receipt, or exactly one matching claim in Track Claim Status"),
             ar(),
             n("Check and Update", "section 04"),
         )),
     fig("3.2", "When the loop meets a screen it doesn't know",
         flow(
             n("1 · Known step", "rules for that phase: login, KYC, claim form, transfer form, Aadhaar code, receipt"),
             ar("else"),
             n("2 · Learned fix", "a staff answer is trusted at once; an AI fix after two successes"),
             ar("else"),
             n("3 · One safe AI action", "45 s per call, one retry", "ai"),
             ar("else"),
             n("4 · Ask a person", "their answer becomes a learned fix", "hu"),
         ),
         '<div class="may"><div><b>In this step the model may</b>click a visible button · pick a dropdown option · press Escape · go back</div>'
         '<div class="not"><b>In this step it may not</b>type · submit · verify · request a code</div></div>')],
    [
        ("Customers file through a Chrome extension; staff use a laptop app",
         "One hosted browser for everyone",
         "The member files from their own Chrome. Staff get a visible browser they can pause and take over. The laptop app holds no secrets and gets a short-lived token per claim."),
        ("A screen-driven loop",
         "A fixed step-by-step script",
         "The agent recognises the page it is on, so an unexpected screen is handled where it appears. A record of finished steps means a retry never repeats a submission."),
        ("Order is fixed: rule, learned fix, one AI action, person",
         "The model driving the form",
         "The model is consulted only when rules and learned fixes have nothing, and it gets one action."),
        ("On an unknown screen the model cannot type, submit, verify or request a code",
         "Full browser control for the model",
         "A wrong click can be undone. A wrong filing can't."),
        ("Rules decide the step; a vision model may help find its button",
         "Failing when the portal renames a button",
         "If the known selectors miss, the model returns a position on the screen for the button the rules already chose. That can include Submit, so the filing is still proved afterwards."),
        ("Learned fixes have to earn trust",
         "Keeping every fix forever",
         "Any learned action that fails twice is switched off. Lessons store no member data."),
        ("Prove the filing before reporting success",
         "Trusting the last screen",
         "If EPFO is slow to confirm, the agent looks in Track Claim Status for one matching claim filed today. Anything ambiguous goes to a person."),
        ("A kill switch back to the previous engine",
         "Rolling back with a deploy",
         "Every run can return to the old engine without a release."),
        ("Mask the page text sent when the agent is stuck",
         "Sending the raw text",
         "Long numbers are masked in that text, and bank numbers are masked in logs."),
    ],
    [("2", "journeys on one engine: claims, transfers"), ("1", "AI action at a time on an unknown screen"), ("40 s", "slow-page threshold on the watchdog"), ("~33,900", "lines in the agent module, tests included")],
    ["Chrome extension", "Node.js", "Playwright", "Electron", "LangChain", "Azure OpenAI", "MongoDB", "React"],
    "Release targets (20% faster filing, 30 unassisted claims in a row) are tracked but not reported.",
))

S.append(system(
    "04", "followup", "Following a filed claim to its outcome",
    "FinRight · Check and Update · in production",
    "A filed claim is not a finished one. Someone has to find out what EPFO did with it, and the case has to move.",
    [fig("4.1", "Evidence, cheapest first",
         flow(
             n("Claim filed", "reported once; task moves to “Pending with EPFO”"),
             ar("+5 days"),
             n("1 · Passbook refresh", "only entries dated on or after filing; a transfer must name the source account"),
             ar("no proof"),
             n("2 · Email the customer", "three buttons; reminders on day 1 and day 3", "hu"),
             ar("or"),
             n("3 · Status agent", "customer opens a 30-day link; the agent reads the portal status and screenshots it"),
         )),
     fig("4.2", "Each outcome has one route",
         '<div class="cols"><div class="n"><b>Approved</b><small>dependent tasks open</small></div>'
         '<div class="n"><b>Rejected</b><small>back to FinRight, with a Slack alert</small></div>'
         '<div class="n"><b>In progress</b><small>the check moves 5 days ahead</small></div></div>')],
    [
        ("Passbook first",
         "Asking the customer first",
         "Money in the passbook is proof and takes nobody's time. The customer and the portal are used only when the passbook can't settle it."),
        ("Uncertain means “not settled”",
         "Matching on a similar amount",
         "Only entries dated on or after filing count, and a transfer has to name the source account."),
        ("The status agent only reads",
         "Reusing the filing agent",
         "It finds the row by tracking ID, reads the status and takes a screenshot. It has nothing else to do on the portal."),
        ("Every email step stores its own status and attempts",
         "One job that runs start to finish",
         "After a restart the flow resumes where it stopped."),
        ("One follow-up per member ID",
         "One per case",
         "A transfer across three member IDs is tracked as three."),
        ("Shipped in two stages with separate toggles",
         "Full automation on day one",
         "Semi-automated first, then fully automated. Task updates and full automation switch on independently."),
    ],
    [("5 days", "filing to first check"), ("day 1, 3", "reminders; cycle restarts on day 5"), ("30 days", "status link validity"), ("3", "outcomes, each routed")],
    ["Node.js", "MongoDB", "Playwright", "Zoho CRM", "Slack"],
))

S.append(system(
    "05", "grievance", "Filing grievances on CPGRAMS",
    "FinRight · Grievance Application · in production",
    "Turn a case manager's rough notes into a formal complaint on the government CPGRAMS portal, file it, "
    "and watch for the officer's reply.",
    [fig("5.1", "Drafting: the model writes, a person decides",
         flow(
             n("Rough notes", "from the case manager", "hu"),
             ar(),
             n("Pick a guide", "18 drafting guides + 3 special cases"),
             ar(),
             n("AI draft", "under 1,800 characters; facts unchanged, gaps left as placeholders", "ai"),
             ar(),
             n("Clean-up", "length and portal-safe characters"),
             ar(),
             n("Review", "a person edits and decides when to submit", "hu"),
         )),
     fig("5.2", "Filing: rules, with one narrow fallback",
         flow(
             n("Sign in, fill, attach", "checks the monthly limit and validation errors"),
             ar(),
             n("Submit", "one attempt only"),
             ar(),
             n("Grievance number", "saved; one confirmation email"),
             ar("daily"),
             n("Status check", "status and the officer's reply"),
         ),
         flow(
             n("Field lookup: known field"),
             ar("else"),
             n("Tolerant label match"),
             ar("else"),
             n("AI picks", "only from options on the page", "ai"),
         ))],
    [
        ("The model drafts, a person approves, rules file",
         "The model end to end",
         "Each does the part it is suited to. Nothing is submitted until a person decides."),
        ("Guides per complaint type",
         "One general prompt",
         "18 guides and 3 special cases (international workers, overlapping service, company trusts) carry the category and the facts that matter for that type."),
        ("Missing facts become placeholders",
         "Letting the model fill the gap",
         "It fixes grammar without changing facts. What it doesn't know, the reviewer fills in."),
        ("Page load is retried twice, submit once",
         "The same retry count everywhere",
         "A broken portal must never cause a repeat filing."),
        ("One grievance per member in flight",
         "No guard",
         "Overlapping runs can't double-file, and the customer gets one confirmation email."),
        ("Status check moved to the signed-in dashboard",
         "The public status page",
         "The public page added an OTP, so the check was rebuilt on the dashboard."),
    ],
    [("18 + 3", "drafting guides and special cases"), ("1,800", "character limit on a draft"), ("2:30 AM", "overnight retry"), ("1", "submit attempt")],
    ["Node.js", "Playwright", "LangChain", "Azure OpenAI", "MongoDB", "React"],
))

S.append(system(
    "06", "screener", "Scoring every mutual fund",
    "Thefynprint · Mutual Fund Screener · in production",
    "Give advisors one comparable number per fund, and be able to show exactly where it came from.",
    [fig("6.1", "From raw data to a score with a trace",
         flow(
             grp(n("Daily NAV", "", "ext"), n("Index values", "", "ext"), n("Fund details", "expense ratio, AUM", "ext"), cap="inputs"),
             ar(),
             n("Clean and match"),
             ar(),
             n("Category peers", "large, mid, small and flexi-cap each use their own index"),
             ar(),
             n("4 measures", "percentile rank inside the category"),
         ),
         flow(
             n("Average × confidence", "0.5 / 0.8 / 1.0 by length of history"),
             ar(),
             n("Verdict band", "fixed at 75, 60 and 40"),
             ar(),
             n("Overrides", "under 3 years: Watch · ELSS capped at Review · sector funds: Exit · AUM under ₹5,000 cr: Review"),
             ar(),
             n("Score + verdict", "with a calculation trace"),
         ),
         '<p class="chips"><span>Measures</span>rolling 3-year return over benchmark · share of periods beating the index · downside capture and largest fall · cost with size</p>')],
    [
        ("Rank inside the category only",
         "One ranking across all funds",
         "A small-cap fund and a large-cap fund aren't comparable. Each category is measured against its own index."),
        ("Percentile ranks, averaged",
         "A weighted mix of raw metrics",
         "Four measures in different units land on one 0–100 scale."),
        ("A confidence factor for short histories",
         "Scoring every fund as equal",
         "A fund with a short record shouldn't outrank a long one on thin data."),
        ("House views written as overrides",
         "Folding them into the score",
         "They show up as named rules in the trace instead of hiding inside a number."),
        ("A calculation trace behind every score",
         "The score alone",
         "An advisor can open any fund and see inputs, rank per measure, confidence and overrides."),
        ("A lock on recalculation",
         "Letting runs overlap",
         "Two recalculations can't run at the same time."),
    ],
    [("37,647", "schemes in the database"), ("4", "measures per score"), ("0–100", "one scale"), ("310 → 303", "large-cap list after cleaning")],
    ["Node.js", "MongoDB", "React", "TypeScript"],
    "Not back-tested against later fund performance.",
))

S.append(system(
    "07", "transcript", "Turning an advisory call into a cited note",
    "Thefynprint · Advisory Note extraction engine · in production",
    "Read the transcript of an advisory call and draft the client's note, keeping out anything the call didn't say.",
    [fig("7.1", "From transcript to checked facts",
         flow(
             n("Parse and segment", "numbered lines, no model"),
             ar(),
             n("Repair", "fix names and terms the speech-to-text got wrong", "ai"),
             ar(),
             grp(n("Themed sweeps", "five passes, one topic each", "ai"),
                 n("Line sweep", "what does this line tell us?", "ai"),
                 n("Questions and answers", "kept for a knowledge base", "ai"), cap="in parallel"),
             ar(),
             n("Receipt check", "the quote must be in the cited lines; code, not a model"),
         ),
         flow(
             n("Resolve", "merge what refers to the same thing", "ai"),
             ar(),
             grp(n("Normalise", "values and units", "ai"),
                 n("Verify", "sees only the cited lines, two either side", "ai"), cap="in parallel"),
             ar(),
             n("Compose", "the advisory note, from checked facts", "ai"),
         ))],
    [
        ("No receipt, no fact",
         "Asking the model if it is sure",
         "Every fact carries line numbers and a quote. Plain code checks the quote is really there. If not, the fact is dropped."),
        ("The verifier sees only the cited lines",
         "Giving it the whole call",
         "With the full context a model talks itself into agreeing. With only the receipt it has to judge the receipt."),
        ("A doubtful fact is kept but not promoted",
         "Deleting it",
         "An invented quote is a fact about the text, so code drops it. A doubtful meaning is a judgement, so it is marked and can't go into the note as confirmed."),
        ("Two kinds of sweep over the same call",
         "One large prompt",
         "Themed sweeps miss the aside that fits no theme. The line sweep misses a fact built from two distant remarks. Duplicates are merged by code."),
        ("Transcript first in every prompt, instructions last",
         "Instructions first",
         "The shared start of the prompt can be cached between passes. Tokens and cached tokens are recorded per pass."),
        ("Drop the coverage pass from the main path",
         "Keeping every check",
         "It took 85 of 149 seconds on a measured run and looked for missed facts, not wrong ones. The checks against invented facts stayed."),
        ("Mask before embedding",
         "Filtering at search time",
         "Questions and answers are embedded only from a masked copy, so one client's details can't surface in another's note."),
    ],
    [("5 + 1", "themed sweeps and a line sweep"), ("2", "checks on every fact: code, then model"), ("85 s", "removed from a 149 s run"), ("0", "fallback models")],
    ["Node.js", "Azure OpenAI", "JSON Schema output", "Embeddings", "MongoDB", "Jest"],
    "Accuracy against a hand-annotated set of calls. Search over the stored embeddings is not built yet.",
))

SYSTEMS = "".join(S)

# ---------- system map ----------
MAP = [
    ("01", "#extraction", "Get the member's EPFO data", "Built-in Playwright scraper, with a Chrome extension as the second route", "login → passbook + service history"),
    ("02", "#rules", "Find what will block the claim", "Rule engine: 9 rule groups, 43 issue codes, no LLM", "record → coded issues"),
    ("", "#other", "Plan the fix", "Plan of Action, turned into a task dependency graph", "issues → ordered tasks"),
    ("03", "#claims", "File it on the EPFO portal", "Chrome extension for the member, laptop app for staff, rules first, AI only when stuck", "task → filed claim + receipt"),
    ("05", "#grievance", "Or escalate on CPGRAMS", "AI drafts, a person approves, rules file", "notes → grievance number"),
    ("04", "#followup", "Follow it to an outcome", "Passbook first, then the customer, then the portal", "filed claim → approved / rejected / in progress"),
]
maprows = "".join(
    f'<a class="st" href="{href}"><span class="k">{no or "–"}</span><span class="b"><b>{t}</b><small>{d}</small></span><span class="io">{io}</span></a>'
    for no, href, t, d, io in MAP)

# ---------- other work ----------
OTHER = [
    ("FinRight and Thefynprint", [
        ("Dynamic Task Mind Map", "Turns a frozen Plan of Action into a dependency graph of tasks with owners and due dates. 65 issue types, 191 steps.", ""),
        ("Call Dialer", "Two ranked queues on one engine. Next call is the highest-priority due lead with no live call and a free agent. Queue polled every 20 s.", "Production"),
        ("In-house booking service", "Replaces a third-party scheduler: working hours, holidays, round-robin or group calls, Google Calendar. A unique index settles two people booking the same slot, and a repeated request returns the first booking.", "2026"),
        ("Domestic and Global Fund Analyzer", "XIRR from dated cash flows, an index comparison that replays the client's own purchases, look-through allocation, overlap and cost.", "Production"),
        ("Content Management System", "Internal platform: five workspaces, module-level permissions, 685 backend test files. The screener, analyzer and advisory notes (section 07) were built as modules inside it.", "Production"),
        ("Key Insights on Articles", "AI takeaways drafted in one click, edited and owned by the editor, stored with the article so readers never wait on a model.", "Production"),
        ('Check My PF Report <a href="https://finright.in/check-pf-withdrawability">finright.in/check-pf-withdrawability</a>', "PF health and withdrawability report: balances, blocked amounts and likely claim issues before filing.", "Production"),
        ('FinRight Website <a href="https://finright.in">finright.in</a>', "Greenfield React and Node.js site on EC2 and S3, deployed with GitHub Actions, Zoho lead capture.", "Production"),
        ('Thefynprint <a href="https://thefynprint.com">thefynprint.com</a>', "Consultation and booking platform with publishing; booking, Cashfree payments and lead capture.", "Production"),
        ('FinRight Wealth <a href="https://finrightwealth.com">finrightwealth.com</a>', "Investment advisory: onboarding, Digio KYC, MF Central / Ignosis holdings and portfolio monitoring.", "Production"),
        ("Ticket-to-delivery workflow", "Internal flow that takes a Jira ticket through analysis, branch, implementation, tests, QA and pull request, with gates on protected branches and production config.", "Internal"),
    ]),
    ("Viacom18, through Neosoft", [
        ("VSales", "Internal client-deal sales platform. Owned delivery end to end, from requirements with sales to release and support.", "2022–2025"),
        ("SGO, Sales Grid Optimizer", "Deal valuation with Python optimisation components for real-time TVR calculations. Contributor.", "2022–2025"),
    ]),
    ("Smartdata, Kayosys and Tekshaper", [
        ("Mental Health App, Healthcare Platform", "CBT recovery tracking; patient, doctor and clinic operations. Angular, React, Node.js, MongoDB, GraphQL.", "2021–2022"),
        ("Medical Insurance App, OperrWork, Operr HomeCare, Fashionistaa", "Node.js and MongoDB APIs for a US insurance mobile app; workforce management; fashion e-commerce.", "2019–2021"),
        ("Campervan Booking, Ifada, Cartful, Adroit Banking Forms", "Booking, hybrid e-commerce and banking-form modules in PHP, CodeIgniter, AngularJS and MySQL. Sole owner of Campervan Booking.", "2018–2019"),
    ]),
    ("Built by a FinRight colleague in the same suite, listed for context", [
        ("ManasOS Communications Agent", "L1 support agent that triages customer email, drafts replies and sends approved types after automated checks.", "Team product"),
        ("ManasOS Evolve", "Weekly improvement loop that tests one change at a time and needs a person to promote it.", "Team product"),
        ("CRM Operator", "Keeps Zoho CRM tasks in step with customer emails, only on a certain match.", "Team product"),
        ("TFP Manas OS", "Versioned advisory frameworks rendered into a personalised note, with no LLM at runtime.", "Team product"),
    ]),
]
other = ""
for head, rows in OTHER:
    other += f'<h3 class="oh">{head}</h3><div class="ol">' + "".join(
        f'<div class="o"><div class="on">{a}</div><div class="od">{b}</div><div class="os">{c}</div></div>' for a, b, c in rows) + "</div>"

ROLES = [
    ("Aug 2025 – now", "Technical Team Lead", "Finright Technologies",
     "Lead a 7-engineer team across PF services, advisory and wealth. Own architecture, code review, sprints, AWS releases and incidents."),
    ("Mar 2022 – Aug 2025", "Senior Software Developer", "Neosoft · client Viacom18",
     "Owned VSales end to end; contributed to SGO deal valuation. Recognised by the Sales VP and the CTO."),
    ("Jan 2021 – Feb 2022", "Software Developer", "Smartdata Inc.",
     "CBT mental-health app and a healthcare clinic platform."),
    ("Apr 2019 – Jan 2021", "Software Engineer", "Kayosys",
     "US medical-insurance APIs, OperrWork, Operr HomeCare. Migrated AngularJS to Angular 7+."),
    ("Aug 2018 – Apr 2019", "Junior Developer", "Tekshaper",
     "Campervan Booking as sole owner; Ifada and Cartful apps."),
]
roles = "".join(
    f'<div class="o"><div class="os">{w}</div><div class="on">{t}<small>{c}</small></div><div class="od">{d}</div></div>'
    for w, t, c, d in ROLES)

CSS = r'''
@font-face{font-family:"Overpass";src:url(__FONT__) format("woff");font-weight:100 900;font-display:swap;unicode-range:U+0000-00B6,U+00B8-FFFF}
:root{--ink:#14161f;--ink-2:#3d4254;--ink-3:#6a7086;--line:#dfe2ea;--panel:#f5f6f9;--blue:#1747d6;--ai:#c2264b;--ai-bg:#fff3f6;--hu:#a15c07;--hu-bg:#fff8ea;--grid:#eceef4;
  --font:"Overpass","Segoe UI","Helvetica Neue",Arial,sans-serif;--mono:ui-monospace,"Cascadia Code",Consolas,monospace}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:72px}
body{margin:0;background:#fff;color:var(--ink);font:400 16.5px/1.6 var(--font);-webkit-font-smoothing:antialiased}
a{color:var(--blue);text-underline-offset:3px}
h1,h2,h3,p,figure,dl,dd{margin:0}
.wrap{width:min(1120px,100% - 48px);margin-inline:auto}
:focus-visible{outline:2px solid var(--blue);outline-offset:2px}

.nav{position:sticky;top:0;z-index:10;background:#fff;border-bottom:1px solid var(--line)}
.nav .wrap{display:flex;align-items:center;gap:20px;height:56px}
.nav .me{font-weight:800;color:var(--ink);text-decoration:none;white-space:nowrap}
.nav ul{display:flex;gap:14px;list-style:none;margin:0 0 0 auto;padding:0;overflow-x:auto;scrollbar-width:none}
.nav ul::-webkit-scrollbar{display:none}
.nav ul a{color:var(--ink-2);text-decoration:none;font-size:14.5px;font-weight:600;white-space:nowrap}
.nav ul a:hover{color:var(--blue)}
.btn{display:inline-block;padding:9px 16px;border:1.5px solid var(--ink);background:var(--ink);color:#fff;font-weight:700;font-size:14.5px;text-decoration:none;white-space:nowrap}
.btn.alt{background:#fff;color:var(--ink)}
.btn:hover{background:var(--blue);border-color:var(--blue);color:#fff}

.intro{padding:56px 0 40px;display:grid;grid-template-columns:1fr 168px;gap:40px;align-items:start}
.intro .role{font:600 13px/1 var(--mono);color:var(--ink-3);letter-spacing:.04em;text-transform:uppercase}
.intro h1{font-size:clamp(34px,4.6vw,54px);font-weight:800;letter-spacing:-.025em;line-height:1.08;margin:14px 0 18px;max-width:17em}
.intro p{color:var(--ink-2);max-width:40em;font-size:18px}
.intro p+p{margin-top:12px}
.intro img{width:168px;height:200px;object-fit:cover;object-position:68% 50%;border:1px solid var(--line)}
.intro .acts{display:flex;flex-wrap:wrap;gap:10px;margin-top:24px}
.nums{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1.5px solid var(--ink);border-bottom:1px solid var(--line)}
.nums div{padding:14px 16px 14px 0}
.nums div+div{padding-left:16px;border-left:1px solid var(--line)}
.nums dt{font:700 22px/1.2 var(--mono);letter-spacing:-.02em}
.nums dd{font-size:13.5px;color:var(--ink-3);line-height:1.4;margin-top:2px}
.nums.five{grid-template-columns:repeat(5,minmax(0,1fr))}

section{padding:72px 0 0}
.sh{display:grid;grid-template-columns:64px 1fr;gap:0 8px;align-items:baseline;border-top:1.5px solid var(--ink);padding-top:16px}
.sh .no{font:700 15px/1 var(--mono);color:var(--blue)}
.sh h2{font-size:clamp(24px,2.8vw,32px);font-weight:800;letter-spacing:-.02em;line-height:1.15}
.sh .meta{font:500 12.5px/1.5 var(--mono);color:var(--ink-3);margin-top:6px}
.problem,.lede{margin:18px 0 0 72px;max-width:44em;color:var(--ink-2);font-size:17.5px}
.sys h3,.sub{font:700 12.5px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3);margin:32px 0 10px}

.legend{display:flex;flex-wrap:wrap;gap:8px 20px;margin:20px 0 0;font-size:13.5px;color:var(--ink-2)}
.legend span{display:inline-flex;align-items:center;gap:8px}
.legend i{width:22px;height:14px;border:1.5px solid var(--ink);background:#fff}
.legend .ai{border-color:var(--ai);background:var(--ai-bg)}.legend .hu{border-color:var(--hu);background:var(--hu-bg)}.legend .ext{border-style:dashed;border-color:#8a90a6}

.map{margin-top:24px;border:1px solid var(--line)}
.st{display:grid;grid-template-columns:64px 1.5fr 1fr;gap:0 8px;align-items:center;padding:14px 16px 14px 0;color:inherit;text-decoration:none;position:relative}
.st+.st{border-top:1px solid var(--line)}
.st:hover{background:var(--panel)}
.st .k{font:700 14px/1 var(--mono);color:var(--blue);text-align:center}
.st+.st .k::before{content:"";position:absolute;left:31px;top:-9px;height:18px;width:2px;background:var(--ink)}
.st+.st .k::after{content:"";position:absolute;left:27px;top:4px;border:5px solid transparent;border-top-color:var(--ink);border-bottom:0}
.st b{display:block;font-size:17px}
.st small{color:var(--ink-2);font-size:14.5px}
.st .io{font:500 12.5px/1.5 var(--mono);color:var(--ink-3)}

.flow+.flow:has(.cap){margin-top:38px}
.dg{margin-top:24px;border:1px solid var(--line);padding:18px 20px 22px;background:#fff linear-gradient(var(--grid) 1px,transparent 1px) 0 0/100% 24px}
.dg figcaption{font-size:14.5px;font-weight:700;margin-bottom:26px;background:#fff;display:inline-block;padding-right:10px}
.dg figcaption span{font:600 12px/1 var(--mono);color:var(--ink-3);margin-right:10px;text-transform:uppercase;letter-spacing:.04em}
.flow{display:flex;align-items:stretch}
.flow+.flow,.cols+.flow{margin-top:18px}
.n{flex:1 1 0;min-width:0;border:1.5px solid var(--ink);background:#fff;padding:9px 11px;line-height:1.35}
.n b{display:block;font-size:14.5px;font-weight:700}
.n small{display:block;font-size:12.5px;color:var(--ink-2);margin-top:3px}
.n.ai{border-color:var(--ai);background:var(--ai-bg)}
.n.hu{border-color:var(--hu);background:var(--hu-bg)}
.n.ext{border-style:dashed;border-color:#8a90a6}
.grp{flex:1.25 1 0;min-width:0;display:flex;flex-direction:column;gap:8px;position:relative}
.grp .n{flex:1 1 auto}
.grp .cap{position:absolute;top:-17px;left:0;font:500 11px/1 var(--mono);color:var(--ink-3);text-transform:uppercase;letter-spacing:.05em;background:#fff;padding-right:6px}
.ar{flex:0 0 30px;align-self:center;height:2px;background:var(--ink);position:relative}
.ar[data-l]{flex-basis:58px}
.ar::after{content:"";position:absolute;right:-1px;top:50%;translate:0 -50%;border:5px solid transparent;border-left-color:var(--ink);border-right:0}
.ar[data-l]::before{content:attr(data-l);position:absolute;left:0;right:6px;top:-17px;text-align:center;font:500 11px/1 var(--mono);color:var(--ink-2);white-space:nowrap}
.cols{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.chips{margin-top:16px;font-size:13.5px;color:var(--ink-2);background:#fff;padding:2px 0}
.chips span,.stack span{font:600 11.5px/1 var(--mono);text-transform:uppercase;letter-spacing:.05em;color:var(--ink-3);margin-right:10px}
.may{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:16px;font-size:13.5px}
.may div{border:1.5px solid var(--ai);background:var(--ai-bg);padding:9px 11px}
.may .not{border-style:dashed;background:#fff}
.may b{display:block;font-size:13.5px}

.adr{border-top:1.5px solid var(--ink)}
.adr .r{display:grid;grid-template-columns:1.15fr .85fr 1.7fr;gap:0 24px;padding:11px 0;border-bottom:1px solid var(--line);font-size:15.5px;line-height:1.5}
.adr .h{font:600 11.5px/1 var(--mono);text-transform:uppercase;letter-spacing:.05em;color:var(--ink-3);padding:9px 0}
.adr .d{font-weight:700}
.adr .i{color:var(--ink-3)}
.adr .w{color:var(--ink-2)}
.sys .nums{margin-top:28px}
.open{margin-top:14px;font-size:14.5px;color:var(--ink-2)}
.open span{font:600 11.5px/1 var(--mono);text-transform:uppercase;letter-spacing:.05em;color:var(--hu);margin-right:10px}
.stack{margin-top:10px;font-size:14.5px;color:var(--ink-2)}

.oh{font-size:15px;font-weight:700;margin:28px 0 0;padding-bottom:8px;border-bottom:1.5px solid var(--ink)}
.o{display:grid;grid-template-columns:1fr 2fr 120px;gap:0 24px;padding:11px 0;border-bottom:1px solid var(--line);font-size:15px;line-height:1.5}
.on{font-weight:700}
.on a{display:block;font:500 12.5px/1.6 var(--mono)}
.on small{display:block;font-weight:500;color:var(--ink-3);font-size:14px}
.od{color:var(--ink-2)}
.os{font:500 12.5px/1.7 var(--mono);color:var(--ink-3)}
.roles .o{grid-template-columns:170px 1fr 2fr}
.cv{display:flex;flex-wrap:wrap;gap:10px 24px;align-items:center;margin-top:24px;padding:18px 20px;background:var(--panel);border:1px solid var(--line)}
.cv p{flex:1 1 280px;font-size:15.5px;color:var(--ink-2)}
footer{margin-top:72px;border-top:1.5px solid var(--ink);padding:20px 0 40px;font-size:14.5px;color:var(--ink-3)}
footer .wrap{display:flex;flex-wrap:wrap;gap:8px 24px;justify-content:space-between}

@media (max-width:900px){
  .flow{flex-direction:column}
  .n,.grp{flex:0 0 auto}
  .grp{padding-top:14px}
  .grp .cap{top:-3px}
  .ar,.ar[data-l]{flex:0 0 22px;width:2px;height:22px}
  .ar::after{right:auto;top:auto;bottom:-1px;left:50%;translate:-50% 0;border:5px solid transparent;border-top-color:var(--ink);border-bottom:0}
  .ar[data-l]::before{left:12px;right:auto;top:5px}
  .dg{background:#fff}
}
@media (max-width:760px){
  body{font-size:16px}
  .wrap{width:calc(100% - 32px)}
  .nav .btn{display:none}
  .intro{grid-template-columns:1fr;padding-top:36px;gap:24px}
  .intro img{width:104px;height:124px;order:-1}
  .nums,.nums.five{grid-template-columns:1fr 1fr}
  .nums div,.nums div+div{padding:12px 12px 12px 0;border-left:0;border-bottom:1px solid var(--line)}
  .nums{border-bottom:0}
  section{padding-top:56px}
  .sh{grid-template-columns:40px 1fr}
  .problem,.lede{margin-left:0}
  .st{grid-template-columns:44px 1fr;padding-right:12px}
  .st .io{grid-column:2;margin-top:4px}
  .st+.st .k::before{left:21px}.st+.st .k::after{left:17px}
  .dg{padding:14px 14px 18px}
  .cols,.may{grid-template-columns:1fr}
  .adr .h{display:none}
  .adr .r,.o,.roles .o{grid-template-columns:1fr;gap:3px}
  .adr .i::before{content:"Instead of: ";font:600 11px/1 var(--mono);text-transform:uppercase;letter-spacing:.04em}
  .adr .w::before{content:"Why: ";font:600 11px/1 var(--mono);text-transform:uppercase;letter-spacing:.04em;color:var(--ink-3)}
}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{.nav{position:static}.dg,.adr .r,.o{break-inside:avoid}}
'''.replace("__FONT__", FONT)

HTML = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nitin Kumar · Technical Team Lead · System design notes</title>
<meta name="description" content="Nitin Kumar, Technical Team Lead. How the EPFO automation, claim filing agents and wealth tools I built are designed, and why.">
<style>{CSS}</style>
</head>
<body>
<header class="nav"><div class="wrap">
  <a class="me" href="#top">Nitin Kumar</a>
  <ul>
    <li><a href="#map">Map</a></li>
    <li><a href="#extraction">Extraction</a></li>
    <li><a href="#rules">Rule engine</a></li>
    <li><a href="#claims">Claim agent</a></li>
    <li><a href="#followup">Follow-up</a></li>
    <li><a href="#grievance">Grievance</a></li>
    <li><a href="#screener">Screener</a></li>
    <li><a href="#transcript">Call notes</a></li>
    <li><a href="#infra">Infra</a></li>
    <li><a href="#other">Other work</a></li>
    <li><a href="#experience">Experience</a></li>
  </ul>
  <a class="btn" href="{CV}" download>Resume (PDF)</a>
</div></header>

<main class="wrap" id="top">
<div class="intro">
  <div>
    <p class="role">Technical Team Lead · Mumbai · 8+ years</p>
    <h1>I build automation that has to work on systems I don't control.</h1>
    <p>EPFO, CPGRAMS, payment gateways, CRMs. At FinRight I lead seven engineers and still design the hard parts myself: a Chrome extension and browser agents that file PF claims, a rule engine that finds what will block them, the follow-up that closes each case, and an AI pipeline that turns advisory calls into cited notes.</p>
    <p>This page is the design notes. For each system: how it flows, what I chose, what I chose it over, and why.</p>
    <div class="acts"><a class="btn" href="#map">Start at the system map</a><a class="btn alt" href="{CV}" target="_blank" rel="noopener">Open resume</a><a class="btn alt" href="mailto:nk9991135923@gmail.com">nk9991135923@gmail.com</a></div>
  </div>
  <img src="{PHOTO}" alt="Nitin Kumar at his desk">
</div>
<dl class="nums five">
  <div><dt>7</dt><dd>engineers on the team I lead</dd></div>
  <div><dt>100K+</dt><dd>users across the platforms</dd></div>
  <div><dt>~300</dt><dd>leads a day</dd></div>
  <div><dt>−40%</dt><dd>EC2 cost</dd></div>
  <div><dt>−20%</dt><dd>MongoDB Atlas cost</dd></div>
</dl>

<section id="map">
  <header class="sh"><span class="no">00</span><div><h2>System map: one PF case, start to finish</h2><p class="meta">FinRight · each row links to its section</p></div></header>
  <p class="lede">A member arrives wanting their provident fund money. These are the stages their case goes through, and the system behind each.</p>
  <div class="map">{maprows}</div>
  <div class="legend"><span><i></i>Rules, deterministic</span><span><i class="ai"></i>AI, fenced</span><span><i class="hu"></i>A person</span><span><i class="ext"></i>External data</span></div>
</section>
{SYSTEMS}
<section id="infra">
  <header class="sh"><span class="no">08</span><div><h2>Infrastructure cost</h2><p class="meta">FinRight · AWS and MongoDB Atlas</p></div></header>
  <p class="lede">I own releases, monitoring and production incidents on AWS. Two changes cut the bill without touching the product.</p>
  <figure class="dg"><figcaption><span>Fig 8.1</span>Before and after</figcaption>
    <div class="flow"><div class="n ext"><b>EC2 instances</b><small>running around the clock</small></div><i class="ar"></i><div class="n"><b>Off-hours scheduling</b><small>instances stop outside working hours</small></div><i class="ar"></i><div class="n"><b>−40% EC2 cost</b></div></div>
    <div class="flow"><div class="n ext"><b>MongoDB Atlas</b><small>backups held in Atlas</small></div><i class="ar"></i><div class="n"><b>AWS Backup</b><small>backups moved out of Atlas</small></div><i class="ar"></i><div class="n"><b>−20% Atlas cost</b></div></div>
  </figure>
</section>

<section id="other">
  <header class="sh"><span class="no">09</span><div><h2>Other work</h2><p class="meta">One line each</p></div></header>
  {other}
</section>

<section id="experience">
  <header class="sh"><span class="no">10</span><div><h2>Experience</h2><p class="meta">Five companies since 2018</p></div></header>
  <div class="ol roles" style="margin-top:20px;border-top:1px solid var(--line)">{roles}</div>
  <div class="ol"><div class="o"><div class="on">Education</div><div class="od">B.Tech, UIET, Kurukshetra University, 2014–2018. CGPA 8.1.</div><div class="os"></div></div>
  <div class="o"><div class="on">Recognition</div><div class="od">Skin in the Game Award, Finright Technologies. Recognised by the Sales VP and CTO at Viacom18.</div><div class="os"></div></div></div>
  <div class="cv"><p>The resume has the full history and the complete technology list in two pages.</p><a class="btn" href="{CV}" download>Download resume (PDF)</a><a class="btn alt" href="{CV}" target="_blank" rel="noopener">Open in browser</a></div>
</section>
</main>

<footer><div class="wrap"><span>Nitin Kumar · Mumbai · <a href="mailto:nk9991135923@gmail.com">nk9991135923@gmail.com</a></span><span>Figures as of December 2026. Anything not yet measured is labelled.</span></div></footer>
</body>
</html>
'''
for p in out_paths:
    open(p, "w", encoding="utf-8", newline="\n").write(HTML)
    print("wrote", p, len(HTML))
