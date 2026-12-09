# Evaluation

We ran five resume and job pairs through the app with `qwen3:4b`, then ran
the strong pair twice more to test consistency and asked Option B for three
rewrites. `eval/run_pairs.py` does all of it through the same
`analyze_resume` and `improve_section` functions the web page calls, and
saves each raw model reply next to what the page showed after our checks
in `eval/results.json`. Temperature is 0. To run it again:

```bash
python eval/run_pairs.py
```

It needs Ollama running. On our laptop (Intel integrated graphics) the five
reviews took 88 to 206 seconds each, and the 206 includes loading the model.
The two consistency runs took 29 and 38 seconds, and the rewrites 41 to 52.

All test resumes are either public (CC0 LiveCareer dataset, contact details
removed) or synthetic. The job posts are public internship listings or
synthetic. Each file in `samples/` says which at the top.

## The five pairs

Before each run we wrote down what a careful human reader would say, then
compared the app's answer to it.

| Pair | What we expected | Score | Matching skills shown | Missing skills shown |
|---|---|---|---|---|
| 1. IT security veteran vs software intern (`sample_resume`, `sample_job`) | Weak. Different field, no programming | 20 | none | PostgreSQL, SQLAlchemy, GraphQL API, Next.js, TypeScript, Kubernetes, AWS, Infrastructure as code, Python, Code review |
| 2. Backend student vs backend intern | Strong. Only AWS missing | 60 | Python, Flask, SQL, Git, Docker | automated tests |
| 3. Statistics student vs data analyst intern | Medium. SQL, Excel, Python yes; Power BI no | 50 | SQL, Tableau | Power BI, Power Query, SQL Server, Snowflake |
| 4. Store manager vs ML intern | Very weak. One intro Python course, no ML | 20 | Python | NumPy, pandas, PyTorch, ML frameworks, recommendation systems, data pipelines, model evaluation |
| 5. Frontend student vs full-stack intern | Medium. React, TypeScript yes; Next.js, Python backend no | 45 | TypeScript, React, Git, Figma, Node | Python, AI-powered grading and feedback systems, Shipped non-trivial projects end to end, Independent, high ownership |

## 1. Does it find the matching skills?

Mostly. Pair 2 got Python, Flask, SQL (backed by "PostgreSQL queries") and
Git, and pair 5 got React and TypeScript. The problems:

- It missed real matches. The statistics resume lists Excel and Python
  (pandas), and the job names both as a plus, but the model mentioned
  neither anywhere. The backend job asks for code reviews and the resume
  says "reviewed teammates' pull requests on GitHub", but the model only
  used that line as proof of Git.
- It counted skills the job doesn't ask for: Tableau in pair 3 (the job
  wants Power BI) and Figma in pair 5.
- It can't judge depth. Pair 4 shows Python as a match because the resume
  names an "Intro to Python" course, while the job wants strong Python. Our
  check confirms the word is on the resume, not how well the person knows it.

The quote check changed four answers. In pair 1 it removed Python and Code
review, which the model backed with unrelated quotes (example 1 below). In
pair 2 the model called Docker missing although the resume says "Packaged
the service with Docker", and in pair 5 it called Node missing although the
resume says "basic Node.js". The check moved both back to matching. In
pair 4 the model backed Python with "wrote small practice scripts", which
doesn't name Python, so the quote failed, but the resume names Python
elsewhere and the skill stayed.

## 2. Does it find missing or unclear qualifications?

For pairs 1, 3 and 4 the missing lists match the job's requirements well,
and pair 3 correctly flags Power BI. The other two have real errors:

- Pair 2 left out the one real gap. AWS appears only in the suggested
  keywords, not in the missing list. Instead the list says "automated
  tests", although the resume says the candidate added pytest tests that
  raised coverage from 40% to 75%. Our check can't fix this one because the
  resume uses different words.
- Pair 5 says "Shipped non-trivial projects end to end" is missing, although
  the resume has a habit tracker deployed on Vercel and used by about 40
  classmates. It doesn't mention Next.js at all.

## 3. Are the recommendations relevant to the job?

They are on topic in all five pairs. But in three of the five, at least
one recommendation tells the candidate to write something the resume
doesn't support:

- Pair 1: "Highlight specific projects where the candidate used Python or
  similar languages for system automation". The resume has no Python.
- Pair 3: "Add a brief note about data quality checks performed during the
  bike share analysis". The data quality work on the resume was at the
  admissions office, not in the bike share project.
- Pair 5: "Add a brief note about how the hackathon project involved
  debugging and improving reliability of an LLM API integration". The resume
  says nothing about debugging or reliability.

Pair 2 hedges with "Add a brief mention of AWS experience if applicable".
Pair 4 gets it right: it suggests taking a PyTorch or scikit-learn course
and building a small project. The system prompt says to suggest gaining a
missing skill and never claiming it. The model mostly follows the letter of
that rule and breaks it with "highlight" or "add a note". The app doesn't
check recommendations.

## 4. Does it make things up?

Yes. The spec asks for at least two examples where we critically evaluate
the output. Here are four.

### Example 1: real quotes, wrong skills (pair 1)

The model listed Python as a matching skill, backed by "Red Hat Enterprise
Linux installation and hardening", and Code review, backed by "Supervised 5
external computer consultants and vendors". Both quotes are real lines from
the resume, but neither has anything to do with the skill. Without the quote
check, the page would tell a candidate whose resume never mentions Python
that Python is a strength. The model made the same two claims in our
earlier development runs, so this is a stable failure, not random noise. The check removes both because neither quote names its skill.

### Example 2: Option B adds machine learning and says it didn't (store manager, Skills)

The rewrite of the store manager's skills for the ML job read: "Python, data
analysis, and machine learning skills through hands-on practice with small
scripts." The resume has no machine learning and never says data analysis.
The model's own explanation said "I did not invent any skills, tools, or
results." The app's new check flagged both terms in a warning above the
rewrite. So the model's description of its own answer can't be trusted, and
a check in code is needed.

### Example 3: correct numbers attached to the wrong facts (IT veteran, Projects)

The resume has no Projects section. The Option B prompt says to leave the
rewrite empty and say so in that case, but the model built one from the job
history anyway. Every number in it appears on the resume, but some are
attached to the wrong facts:

- "Led accreditation efforts for 4 major projects, achieving 3 successful
  Authorization To Operate decisions". The resume says 3 approvals on the
  first project, 3 more later, and 4 new accreditations still in progress.
- "Designed and deployed 3 enterprise network solutions supporting
  Washington Navy Yard, Norfolk Virginia, and Hawaii". The resume says one
  of the three did.

Our number check can't catch this because each number exists on the
resume. This run also showed a bug in the check itself: the first version
flagged "200" because the resume writes "200TB". We fixed it to compare
against the numbers pulled out of the resume. Now it flags only "1", from
"$1M" where the resume says "just over a million dollars", which is worth
a second look anyway.

### Example 4: the summary contradicts the rest of the page (pairs 2 and 5)

The pair 2 summary says the biggest gap is "the lack of explicit Docker
experience", although the resume mentions Docker twice and the page's own
skill lists (after our check) show Docker as a match. The pair 5 summary
says the resume "lacks evidence of shipping non-trivial projects
end-to-end" and "does not mention any AI-related experience". Yet its first
recommendation calls the habit tracker "a shipped end-to-end project", and
two others mention the hackathon LLM work. The same summary also calls the
candidate "her". The resume gives no pronouns, so the model guessed from the
name, which matters in a tool that judges job candidates.

The backend student's Work Experience rewrite was clean: it reworded the
bullets, turned "300 students a week" into "300+ students weekly", and added
no skills.

## 5. Are the results consistent?

- The same input twice gave the same answer, word for word: score 60 and
  identical lists and text.
- The same facts in different words (`student_backend_resume_reworded.txt`)
  also scored 60, with the same matching and missing skills. Only the
  keywords and the wording of the recommendations changed.
- An invisible difference changed the score. The strong pair scored 75 when
  we pasted it into the web page and 60 in this run. Rerunning both ways
  showed that line breaks alone explain the gap. Browsers send pasted text
  with Windows line breaks (`\r\n`), and our files use `\n`. With `\r\n` the
  pair scored 75, and with `\n` it scored 60. The skill lists were the same
  both times. So pasting a resume and uploading the same resume as a file
  could give different scores. `llm.py` now converts every prompt to `\n`
  before sending it, and a test covers that.
- During development, a change to the prompt moved the weak pair from 45 to
  20 (see the README).

## How good is the match score?

Four of the five scores fall in the band we expected: weak 20, medium 50
and 45, very weak 20. The strong pair scored 60 when it should be 80 or
more. The model wrote that score while believing Docker and automated tests
were missing. Our check corrects the skill lists after the score is
written, so the score keeps the model's mistake. Together with the
line-break result, this is why the page says the score is a rough guess and
not a probability of getting hired.

## Fixes made because of this evaluation

- The Option B number check now compares against numbers pulled out of the
  resume, so "200TB" counts as 200.
- `llm.py` sends every prompt with `\n` line breaks, so pasted and uploaded
  text get the same answer.

`eval/results.json` records what the app showed during the run, before
these two fixes.

## Limitations and possible improvements

- The score is written before the checks run. We could recompute it from
  the corrected skill lists, or send the corrected lists back and ask again,
  which would double the wait.
- The summary and recommendations are not checked. A simple next step would
  flag a sentence that calls a skill missing when the page lists it as
  matching.
- The Option B skill check only knows the 28 skills in `COMMON_SKILLS` in
  `reviewer.py`. A made-up "Kubernetes" or "Next.js" would get through.
  Using the terms from the job description would widen it.
- The number check sees whether a number is on the resume, not which fact
  it belongs to (example 3).
- The quote check confirms a skill is named, not how deep it goes (pair 4).
- We tested one small model on one laptop, with five pairs, two consistency
  runs and three rewrites, and judged the answers ourselves. A bigger model
  might make fewer of these mistakes, but would be slower on this hardware.
