# Writing Rules

These rules apply to every page of a manual, every README, every docstring and code comment, every test name and test comment, every message a kit prints, every commit message, and every reply to the configuration management lead. The same rules are in cm-kit, CMDB-kit, and atcv1. A change that breaks one is unfinished. Vale and the tests check what a machine can check, and the list at the end covers the rest.

This page quotes the forms it rules out, so Vale does not read it.

## Readers

The manuals are for the people who run the kits and the people whose work the kits read: the configuration management lead, the analysts, the requirements developer, the developers, and the pipeline engineer. They know their tools and have never seen these repositories. A page is written so a reader can do the task on a new computer with the page and the pages it names.

What a page needs from outside the set of manuals is written into the set.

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

A colon inside a sentence introduces no list. Write the sentence, or write a real list or headings.

Say what does the job, and what the reader sees. "The loader records the commit" tells the reader what to rely on. "Nothing records the commit" leaves them to work out what does. A sentence built on no, none, or empty does the same: "The command shows no line" leaves them to work out what happens, where "The next prompt appears when the command ends" tells them. Name the role in place of everyone or anyone. Where a job is still to be done, name the step or the role that does it. The `Kit.SayWhatIsThere` check reports the common forms.

State what a thing does now. When it changed, what it replaced, and why stay out of pages and code. Git keeps that record.

Keep a hedge the facts need. "The request may have failed" stays as it is. A shorter sentence that turns a hedge into a fact says something else.

Say the action first, then point to the page that explains it. "Set the token. See [Tokens]." or "Fill the manual again. See Fill cm-kit's Manual on [Filled Manuals]." Leave out the backward forms "as [page] gives", "as [page] shows", "as [page] says", and "What reaches you is", which hold back what to do until the end of the sentence. The `Kit.PageGives` check reports them.

Answer the question and stop.

## Words

Use a system's own name for a thing where the system has one: Azure DevOps Server, ATC, the CM database, a Feature, a pull request, a personal access token.

Use the standard word. "Toward", not "towards". "Cannot", not "can not". "Based on", not "based upon". "After", not "subsequent to". "Affect", not "impact" as a verb. "Or", not "and/or". The `Kit.Usage` check has the list.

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

Name a version by its number or its placeholder, and a thing by what it is. Write "cm-kit 0.18.0", "the `<current-version>` wheels", or "the `cm-pipeline.yml` pipeline". Leave out "earlier", "later", "old", "new", and "previous" as the name of a version or a thing. The reader has to work out which one each word means. "ATC 6.14.0 or later" keeps "later", since the version gives the reference point.

Use US spelling. A product keeps its own spelling in its own names. No ampersand for "and", no em dash, no capitals for emphasis. Acronyms keep their capitals.

## Headings

Give a section a subheading for each idea in it, so a reader can scan to the part they need. A heading starts with no verb. The verb goes in the sentence under the heading. The `Kit.HeadingVerb` check reports one. A role, a step, or a reference section that covers several things, such as the work, what others hand over, and what the kit reads, gets a subheading for each.

A heading is a line of its own with text under it. It names its subject in Title Case: `## Load Report`, not `## What The Report Shows`. It asks no question, opens with no article and no question word, has no number in it, and joins no two subjects with "and". Heading levels run in order.

A paragraph opens with its own sentence. A bold label at the start of a paragraph, or a label with a colon, is a heading written the wrong way.

## Lists And Tables

A list item names its subject. `- The person who checked it in`, not `- Who checked it in`.

The items of one list are all sentences or all fragments, built the same way. Each item ends with a period. Where the list finishes the sentence before it, that sentence takes no colon. The `Kit.ListPeriod` and `Kit.ListLeadIn` checks report both.

Number the steps of a procedure, one action each, in the order the reader does them, as the report How To Document Software asks. Give the command after its step, then what the reader sees. Lists of things take bullets. A page points at a part of another page by its heading.

Facts about several things of one kind go under headings, one heading for each thing, down to the fifth level where they need it, not in a table. A heading is added or removed without touching the others, gives a link its own anchor, and becomes a heading style in Word, where a table row is harder to add or remove and converts badly. A failure is a heading named for its message, with its cause and its fix under it. A table stays only where a tool writes it from the code. Its cells have plain text, code, and links in them, and no bold.

## Commands And Code

A command block shows the command as the reader types it. On a manual page, a command appears in PowerShell and then in Git Bash, each in a block of its own, also where the two are the same. The line above a block names its shell, `PowerShell:` or `Git Bash:`. A page for running a kit in a Linux container, or for setting up a kit's development on Linux, shows its commands in Bash, and the line above each block reads `Bash:`.

A placeholder takes the form `<release>`. The page says what to type in its place where the placeholder first appears, and the Placeholders page lists it.

The line after a command block says what the reader sees when the command works. Where the screen shows more than a line or two, show it as an example block.

A docstring is one sentence that says what the function does. A function that reports a result lists its outcomes.

A comment says what the code does, or what it is for where the code cannot say so. It names no other file, page, or document, and has no dates, history, or record of who asked for it.

A test is named for the outcome it checks: `test_create_makes_the_tables`, not `test_create`.

A message a kit prints names the thing and the place: `No settings file: /path/settings.toml`.

## Checking Your Work

Read the whole page before changing it. A page changed by search and replace collects contradictions, because the parts that were not matched go unread. Where more than a few lines change, write the page again.

Run Vale with the repository's settings, and the repository's clean check. Then read the page once more against this list.

- Every heading names its subject and has one idea.
- No paragraph opens with a bold label.
- Every sentence says what does the job, in plain words, in 25 words or fewer.
- No sentence runs through four or more named things the page has not explained.
- No page states history, who decided, or what was chosen against.
- Every term is explained where the page first uses it, or is in the Glossary.
- Every placeholder is explained where the page first uses it.
- The opening says what the page covers and who does the work.
- A section with commands was followed in a new folder, as written.
