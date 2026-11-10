# Writing Rules

These rules apply to every page of a manual, every README, every docstring and code comment, every test name and test comment, every message a kit prints, every commit message, and every reply to the configuration management lead. The same rules are in cm-kit, CMDB-kit, and atcv1. A change that breaks one is unfinished. Vale and the tests check what a machine can check, and the list at the end covers the rest.

This page quotes the forms it rules out, so Vale does not read it.

## Readers

The manuals are for the people who run the kits and the people whose work the kits read: the configuration management lead, the analysts, the requirements developer, the developers, and the pipeline engineer. They know their tools and have never seen these repositories. A page is written so a reader can do the task on a new computer with the page and the pages it names.

A manual is complete on its own. What a page needs from outside the set is written into the set.

## Voice

Write like a colleague showing someone how to do the job. Talk to the reader as "you" and tell them what to do in the imperative. "Run the load." "Set the variable."

Every paragraph passes one test: can the reader act on it without translating it? Give the action, the command, and what they see when it worked.

A word the checks refuse gets a plainer sentence, never a synonym. Swapping "holds" for "states", "answers", or "includes" keeps the problem.

| Too formal | Right |
| --- | --- |
| The wheel includes the dependencies, so the computer needs no network. | You don't need a network to install. The wheel is the whole kit. |
| The gate answers 1 on an unapproved commit. | The gate exits 1 when the commit's change is unapproved. |
| `-b` makes an error end the command. | `-b` stops the command if the SQL fails. |

## Sentences

Write in the active voice and the present or simple past tense, so the reader sees who does what. "The gate stopped the build", not "the build has been stopped".

One idea per sentence. A step's sentence has 20 words or fewer, and a description's 25 or fewer. A longer sentence becomes two.

Leave out the semicolon. Write two sentences.

Keep stacked clauses and chains of "because this, then that" out.

Say an action with its verb. "Check the records", not "perform a check of the records".

A run of names is a shortcut. "The report states the site, the system, the version, and the media" names four things the reader has not been told about, so they have to leave the page to find out what each one is. Say what each one is, in its own sentence, and let a table list the rest. Vale reports a run of four or more.

A colon inside a sentence introduces no list. Write the sentence, or write a real list or a table.

Say what does the job. "The loader records the commit" tells the reader what to rely on. "Nothing records the commit" leaves them to work out what does. Where a job is still to be done, name the step or the role that does it.

State what a thing does now. When it changed, what it replaced, and why stay out of pages and code. Git keeps that record.

Keep a hedge the facts need. "The request may have failed" stays as it is. A shorter sentence that turns a hedge into a fact says something else.

Say the action first, then point to the page that explains it. "Set the token. See [Tokens]." or "Fill the manual again. See Fill cm-kit's Manual on [Filled Manuals]." Leave out the backward forms "as [page] gives", "as [page] shows", "as [page] says", and "What reaches you is", which hold back what to do until the end of the sentence. The `Kit.PageGives` check reports them.

Answer the question and stop.

## Words

Use a system's own name for a thing where the system has one: Azure DevOps Server, ATC, the CM database, a Feature, a pull request, a personal access token.

Use plain words. A word programmers use for their own work gets the everyday word: a command shows its result, it does not print it, and a file is saved in a folder, it does not land there.

Use one word for one action on a page and across a manual: check, not check and verify; delete, not delete and remove.

Leave out phrasal verbs whose meaning their parts do not give, such as spin up, kick off, and find out. Use the one plain verb: start, begin, learn.

Leave out words that claim a quality, such as seamless, robust, and powerful. Say what the thing does, or give the measure.

Explain a term the first time a page uses it, or use plain words. The Glossary defines the kits' own words and the roles.

Name the actor by the role the reader recognizes: the requirements developer, the product owner, the gate.

Leave out invented words and figures of speech. A record does not sit, a table does not hold, a file does not carry, a rule does not bite. Say what the thing does.

A page that ships names no workspace, machine, account, or address. The settings file supplies those values, and a page shows a placeholder such as `<collection>`.

Leave out "every", "all", and "each" where the sentence means them without the word.

A page states no count of a kit's own parts, such as how many record types, commands, or steps it has. A version, a date, a port, an identifier, or a figure a source states is a fact and stays.

Leave out the words that tie a page to a date: currently, now, new, latest, soon, existing, eventually, and as of this writing.

Use US spelling. A product keeps its own spelling in its own names. No ampersand for "and", no em dash, no capitals for emphasis. Acronyms keep their capitals.

## Headings

Give a section a subheading for each idea in it, so a reader can scan to the part they need. A role, a step, or a reference section that covers several things, such as the work, what others hand over, and what the kit reads, gets a subheading for each.

A heading is a line of its own with text under it. It names its subject in Title Case: `## Load Report`, not `## What The Report Shows`. It asks no question, opens with no article and no question word, has no number in it, and joins no two subjects with "and". Heading levels run in order.

A paragraph opens with its own sentence. A bold label at the start of a paragraph, or a label with a colon, is a heading written the wrong way.

## Lists And Tables

A list item names its subject. `- The person who checked it in`, not `- Who checked it in`.

Lists take bullets. Number a list only where the reader does the items in order and each one is short, such as the fields of a form filled top to bottom. A step that has its own commands and what they print stays a heading, and a page points at a step by its heading.

A comparison of the same things made several times over is a table. Failures are a table of the message, its cause, and the fix. Table cells have plain text, code, and links in them, and no bold.

## Manual Layout

A kit's manual is its `docs` folder, published as the project's wiki from the repository. atcv1's is `lab/docs`. A manual is a set of short linked pages.

| Part | Contents |
| --- | --- |
| `Manual.md` | The home page. It says what the kit is, links the section pages, and sends each reader to a first page |
| `Overviews` | One page for the kit, one for a module with the ideas it rests on, and one for an idea no module has |
| `Administration` | One page for a task of the whole system, under Setup or Upkeep: installing, upgrading, setting up servers and agents |
| `Tasks` | One page for a task of the daily work, once the system is set up |
| `Reference` | The catalogs |

A job has one page. Setup, installs, and upgrades are in Administration and nowhere else. A task page that needs the system set up says so under Prerequisites, naming the Administration page, and repeats none of its steps.

A section has a page of its own beside its folder, such as `Tasks.md` beside `Tasks`, which lists the section's pages with a line on each. The page opens by saying which work belongs in the section.

A file is named for its page's title, with a hyphen for a space, as in `First-Run.md`. A file named `.order` in a folder lists that folder's pages in the order the wiki shows them.

A page names another page by its title, as a link, and a part of it by the part's heading.

## Page Kinds

A page covers one task or one subject. It opens with a paragraph that says what it covers and who does the work.

An overview page says what a module does under Behavior, lists its commands under Commands, and names the records it owns under Records.

An administration page covers one task of the whole system. Its steps are under Steps, in order, each under a heading that ends with the domains it applies to: `(A)` for Alpha, `(B)` for Bravo, or `(A/B)` for both. After Steps come Check and Failures.

A task page runs in this order.

- The opening, which says what the task is, who does it, and when.
- Prerequisites, which say what the reader has before starting and name the page that gets them there. A token is named with its scopes.
- Steps, each under a heading of its own that names it. A step gives the action, then the command, then what the reader sees.
- Check, which says what a good result looks like.
- Untested, where a step has yet to be run end to end, with the run that would prove it.
- Failures, as a table of the message, its cause, and the fix.

A team page states the team's workflow and how to start, and ends with a table of the team's jobs, each naming the page that covers it.

A reference page is a catalog that changes in the same commit as the code it describes. Tests compare the generated pages with the code.

## Commands And Code

A command block shows the command as the reader types it. A command appears in PowerShell and then in Bash, each in a block of its own, also where the two are the same. The line above a block names its shell, `PowerShell:` or `Bash:`.

A placeholder takes the form `<release>`. The page says what to type in its place where the placeholder first appears, and the Placeholders page lists it.

The line after a command block says what the reader sees when the command works. Where the screen shows more than a line or two, show it as an example block.

A docstring is one sentence that says what the function does. A function that reports a result lists its outcomes.

A comment says what the code does, or what it is for where the code cannot say so. It names no other file, page, or document, and has no dates, history, or record of who asked for it.

A test is named for the outcome it checks: `test_create_makes_the_tables`, not `test_create`.

A message a kit prints names the thing and the place: `No settings file: /path/settings.toml`.

## Checking Your Work

Read the whole page before changing it. A page changed by search and replace collects contradictions, because nothing reads the parts that were not matched. Where more than a few lines change, write the page again.

Run Vale with the repository's settings, and the repository's clean check. Then read the page once more against this list.

- Every heading names its subject and has one idea.
- No paragraph opens with a bold label.
- Every sentence says what does the job, in plain words, in 25 words or fewer.
- No sentence runs through four or more named things the page has not explained.
- No page states history, who decided, or what was chosen against.
- Every term is explained where the page first uses it, or is in the Glossary.
- Every placeholder is explained where the page first uses it.
- The opening says what the page covers and who does the work.
- A task page was followed in a new folder, step by step, as written.
