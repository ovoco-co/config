# Writing Rules

These rules apply to every page under `docs/`, the README, the model pages, every docstring, every test name, and every message the kit prints. Work that breaks one is unfinished. Vale and the tests check what a machine can check, and the list at the end covers the rest.

This page quotes the forms it rules out, so Vale does not read it.

## Readers

The manual is for the people who run the kit and the people whose work it reads: the configuration management lead, the analysts, the requirements developer, the developers, and the pipeline engineer. They know their tools and have never seen this repository. A page is written so a reader can do the task on a new machine with the page and the pages it names.

The manual is complete on its own. What a page needs from outside the set is written into the set.

## Voice

Write like a colleague showing someone how to do the job. Talk to the reader as "you" and tell them what to do in the imperative. "Run the load." "Set the variable."

Every paragraph passes one test: can the reader act on it without translating it? Give the action, the command, and what they see when it worked.

A word the checks refuse gets a plainer sentence, never a synonym. Swapping "holds" for "states", "answers", or "includes" keeps the problem.

| Too formal | Right |
| --- | --- |
| The wheel includes the dependencies, so the computer needs no network. | You don't need a network to install. The wheel is the whole kit. |
| The gate answers 1 on an unapproved commit. | The gate exits 1 when the commit's change is unapproved. |

## Sentences

Write in the active voice and the present tense, so the reader sees who does what.

One idea per sentence. Keep stacked clauses and chains of "because this, then that" out.

A run of names is a shortcut. "The report states the site, the system, the version, and the media" names four things the reader has not been told about, so they have to leave the page to find out what each one is. Say what each one is, in its own sentence, and let a table list the rest. Vale reports a run of four or more.

A colon inside a sentence introduces no list. Write the sentence, or write a real list or a table.

Say what does the job. "The loader records the commit" tells the reader what to rely on. "Nothing records the commit" leaves them to work out what does.

State what a thing does now. When it changed and why stay out of pages and code. Git keeps that record.

Leave out what the kit chose not to do. A page says what is built and what is still to prove.

Answer the question and stop.

## Words

Use a system's own name for a thing where the system has one: Azure DevOps Server, a Feature, a pull request, a personal access token.

Explain a term the first time a page uses it, or use plain words. The Glossary defines the kit's own words and the roles.

Name the actor by the role the reader recognizes: the requirements developer, the product owner, the gate.

Leave out invented words and figures of speech. A record does not sit, a table does not hold, a file does not carry, a rule does not bite. Say what the thing does.

A page the kit ships names no workspace, machine, account, or address. The settings file supplies those values, and a page shows a placeholder such as `<collection>`.

Leave out "every", "all", and "each" where the sentence means them without the word.

A page states no count of the kit's own parts, such as how many record types, commands, or steps it has. The count changes and the page goes stale.

Leave out the words that tie a page to a date: currently, now, new, latest, soon, existing, eventually, and as of this writing.

Use US spelling. No ampersand for "and", no em dash, no capitals for emphasis. Acronyms keep their capitals.

## Headings

A heading is a line of its own with text under it. It names its subject in Title Case: `## Load Report`, not `## What The Report Shows`. It asks no question, opens with no article and no question word, has no number in it, and joins no two subjects with "and". Heading levels run in order.

A paragraph opens with its own sentence. A bold label at the start of a paragraph, or a label with a colon, is a heading written the wrong way.

## Lists And Tables

A list item names its subject. Lists take bullets, not numbers. A step of a task is a heading, not a numbered item, and a page points at a step by its heading.

A comparison of the same things made several times over is a table. Failures are a table of the message, its cause, and the fix. Table cells have plain text, code, and links in them, and no bold.

## Manual Layout

The manual is the `docs` folder, published as the project's wiki from the repository. It is a set of short linked pages.

| Part | Contents |
| --- | --- |
| `Manual.md` | The home page. It says what the kit is, links the section pages, and sends each reader to a first page |
| `Overviews` | One page for the kit, one for a module with the ideas it rests on, and one for an idea no module has |
| `Tasks` | One page for a task, step by step |
| `Administration` | One page for a task of the whole system, the kits and ATC together, under Setup or Upkeep |
| `Reference` | The catalogs |

A section has a page of its own beside its folder, such as `Tasks.md` beside `Tasks`, which lists the section's pages with a line on each.

A file is named for its page's title, with a hyphen for a space, as in `First-Run.md`. The wiki shows the filename as the title. A file named `.order` in a folder lists that folder's pages in the order the wiki shows them.

A page to come has its title and one line that names the module it is written with. Its section page lists it under Pages To Come.

A page names another page by its title, as a link.

## Page Kinds

A page covers one task or one subject. It opens with a paragraph that says what it covers and who does the work. Where a reader could expect a neighboring subject on the page, the opening names the page that covers it.

An overview page says what a module does under Behavior, lists its commands under Commands, and names the records it owns under Records. It ends with a link to the Exchanges page, which is the one place a handoff between roles is described. Between Behavior and Commands, each idea the module rests on has a heading of its own, and the parts of the idea take headings one level down. A heading names one idea.

An overview page for an idea that no module has explains the idea in the order a reader needs it.

An administration page covers one task of the whole system, such as installing the kits or backing them up. It opens with what the task sets up or keeps and who does it, and an upkeep page says when the task is done. Its steps are under Steps, in order, each under a heading that ends with the domains it applies to: `(A)` for Alpha, `(B)` for Bravo, or `(A/B)` for both. A step has its own content, as a task page's step does: the action, the commands, and what they print. The page draws on cm-kit's, CMDB-kit's, and ATC's instructions, and the reader does the task from the page alone, with no other page open. A command from CMDB-kit or ATC uses this manual's placeholders. After Steps come Check and Failures, as on a task page.

A task page runs in this order.

- The opening, which says what the task is, who does it, and when.
- Prerequisites, which say what the reader has before starting and name the page that gets them there. A token is named with its scopes.
- Steps, each under a heading of its own that names it. A step gives the action, then the command, then what it prints. A page written with numbered steps takes headings when it is next worked on.
- Check, which says what a good result looks like.
- Untested, where a step has yet to be run end to end, with the run that would prove it.
- Failures, as a table of the message, its cause, and the fix.

First Run is the one task page that goes from the repository to a result without sending the reader to another page.

A reference page is a catalog that changes in the same commit as the code it describes. The Records page is generated by `cm record types --markdown`, and a test compares the two. The Commands page and the Settings File page are checked against the code by tests. The Records page names the module that owns each record.

## Commands And Code

A command block shows the command as the reader types it. A command appears in PowerShell and then in Bash, each in a block of its own, also where the two are the same. On an administration page, a step shows the commands of the domains its heading names, each in PowerShell and then in Bash. The line above a block names its shell, `PowerShell:` or `Bash:`. A statement for a SQL tool is in a `sql` block of its own, and the step names the tool.

A placeholder takes the form `<release>`. The page says what to type in its place where the placeholder first appears, and the Placeholders page lists it.

The line after a command block says what the command prints when it works.

A docstring is one sentence that says what the function does. Code names no specification. A function that reports a result lists its outcomes.

A comment says what the code does. It names no other file and has no history in it.

A test is named for the outcome it checks: `test_create_makes_the_tables`, not `test_create`.

A message the kit prints names the thing and the place: `No settings file: /path/settings.toml`.

## Checking Your Work

Read the whole page before changing it. Where more than a few lines change, write the page again.

Vale runs on `docs/`, the README, and `model/`. Then read the page once more against this list.

- Every heading names its subject and has one idea.
- No paragraph opens with a bold label.
- Every sentence says what does the job, in plain words.
- No sentence runs through four or more named things the page has not explained.
- No sentence uses a colon to start a list of names.
- No page states history, who decided, or what was chosen against.
- Every term is explained where the page first uses it, or is in the Glossary.
- Every placeholder is explained where the page first uses it.
- The opening says what the page covers and who does the work.
- A task page was followed in a new folder, step by step, as written.

The tests check the rest. Every page is on its section page and in its folder's `.order` file. Every file is named for its title. Every link reaches a page. Every page opens with a paragraph. Every `cm` command in a command block is one the kit has. Every command is in PowerShell and then Bash, with its shell named above it. Every task page has its Prerequisites, Steps, Check, and Failures in that order. No page points at a step by its number. Every placeholder is on the Placeholders page. The Records, Commands, and Settings File pages match the code.
