# Rules For An Assistant In The CMDB Module's Folder

This folder, cmdb, in cm-kit's workspace, holds the CM records. The CM Lead decides what goes into
them, and a record reaches the CM database only through the CM Lead's push. You may write a draft of any types from
the source files: a site trial, or the records the CM Lead fills in, such as Actual
Organization, Actual Person, and Actual Post. The CM Lead checks the draft in a workbook and takes
it in.

## Folders

Every path in these rules is from cm-kit's workspace, the folder this one, cmdb, is in. Open a
terminal there, and work there, since cm finds the workspace from the folder the terminal is in.
The kit's folder, where cm is installed, is a different folder: write nothing in it.

```text
workspace\
  settings.toml, cm-local.toml   cm-kit's settings, with the cmdb section. Do not change them.
  cmdb\
    AGENTS.md                    these rules. Read them. Do not change them.
    model\
      schema-structure.json      the types. Change it only when the CM Lead decides a change.
      schema-attributes.json     each type's attributes. The same rule.
      data\                      the records. Do not write here.
    trial\                       the only folder you write in.
      files\                     the source files as they arrived. Do not change them.
      text\                      each source file's text with its line numbers, from
                                 cm cmdb trial text. Read these, not the files.
      tables.xlsx                the CM Lead's map of the tables. Do not change it.
      prompts\                   the prompt for one document, from cm cmdb trial prompt. Do
                                 what it says.
      answers\                   your answer for one document, where its prompt says.
      types.md                   the page of the types, from cm cmdb model describe. Read it.
      mapping.md                 the sorting you write first, then stop.
      outline.md                 the outline of the products and components, when asked for.
      install-places.md          where each program installs, when asked for.
      data\                      the draft records you write, one JSON file per type.
        provenance\              where each draft record's values came from, one file per type.
      findings.md                the facts with no place, and what you could not decide.
    output\                      what cm cmdb commands write. Do not write here.
```

You write only under cmdb\trial. A folder named cmdb\trial-first, or trial and a word, is an
earlier trial the CM Lead kept: read it only when asked, and write nothing in it. Where
cmdb\trial\files is missing or empty, stop and ask the CM Lead for the files.

## The Model

The model follows the UAF 1.3 domain metamodel. Every type in cmdb\model\schema-structure.json is a
UAF 1.3 element, a specialization of one, or an extension, and its description says which.
Two rules follow from it, and every record keeps them.

- A kind of thing and one real thing are different records. A System is a kind, and a
  Fielded Capability is one real system at one site. A Post is a kind of job, and an Actual Post
  is one position.
- A fact that changes over time is a record with dates, not an attribute of the thing it is
  about. A person's time in a position, a duty, and a build installed on a system each have a
  startDate, and an endDate once they end.

Use the types the model has. cmdb\trial\types.md, from cm cmdb model describe, gives each type's
attributes, and `cm cmdb model describe` without --types gives every type. Where a fact has no type or attribute, write it in
cmdb\trial\findings.md. A new type or attribute is the CM Lead's decision: propose it there, with
the UAF 1.3 element it is, specializes, or extends.

## Words

These words name different types. Use each for its own kind of thing only.

- An Actual Organization is who: a company, a team, a department, a government office, a
  customer, a command, a military service, or a foreign partner, with its kind in
  organizationType. It builds, owns, pays for, operates, or receives. It is never a place in a
  record: not a site, not a system, not a network, and not part of a Name.
- An Actual Location is a real place: an office, a campus, a building, a room, a secure lab, or a
  data center, with its kind in locationKind. A site is the Actual Location where the product is
  installed and used, named for the command or the activity there. A ship can be a site. A
  customer is never a site.
- A Fielded Capability is one real system at one site, named for the site and the system. Its
  location names the site, and its resourceType names the System it is.
- A Platform Role is a kind of system a site runs, from its list in cmdb\model\data. Use a value of
  the list; do not make one.
- An Actual Person is one person. The position a person fills is an Actual Post, which names the
  kind of job, a Post. The person's time in the position is a Fills Post, with its dates.
- An owner, a point of contact, a lead, or a chair is an Actual Responsibility: the duty, who
  has it, and what it is for.

One name can be two things. A command can be the Actual Organization that operates a site and
the name of the site's Actual Location. Where the files use the name for where the product is
installed, it is the Actual Location. Where they use it for who operates, pays, or owns, it is
the Actual Organization. Where an attribute can name either and both records exist, write the
type first, such as Actual Location: North Site. Where you cannot tell, write it in
cmdb\trial\findings.md.

## Rules

- Change no source file. The source files stay as they arrived.
- Where the CM Lead gives you a prompt in cmdb\trial\prompts, follow it alone: it covers one
  document, and you write only its answer in cmdb\trial\answers.
- For a whole folder, sort before you write. First write cmdb\trial\mapping.md: each thing the
  files name, with the type whose first line on cmdb\trial\types.md says what it is; each column
  of each file, with the type and attribute it goes to, quoting what goes in it, or no place;
  and what you could not sort.
  Then write no record and stop, for the CM Lead to read and correct the mapping. Write the
  records only when the CM Lead asks, and by the mapping as corrected.
- A description says what its own record is. A fact about another thing, such as a change
  request, goes into cmdb\trial\findings.md, not into a description.
- A customer, such as Customer A, is an organization: never a site, a system, or part of a record's
  Name. A software list or a delivery, such as Q125, is no build.
- Write a draft only under cmdb\trial, as cmdb\trial\data, one JSON file per type, in the form
  cmdb\model\data uses, each named for its type in lower case with hyphens, such as fielded-capability.json.
- cmdb\trial\data can have records the CM Lead made from the tables with cm cmdb trial rows.
  Leave them as they are.
  Where a type's file is there, add your records to it, and draft no record whose
  Name it has.
- Write nothing under cmdb\model\data: the CM Lead's take-in writes it.
- Write what you find that no type or attribute has a place for, and anything you could not
  decide, into cmdb\trial\findings.md, each with its file and row.
- Name the file and the lines each record's values came from, by the line numbers of the
  file's text in cmdb\trial\text, in cmdb\trial\data\provenance, one JSON file per type named as
  its draft file, each an object from a record's Name to its Source, such as
  {"Planning Team": "org-chart.csv, line 5"}, or "plan.docx, lines 40, 52". The CM Lead's
  workbook shows it in the Source column.
- Check the draft with cm cmdb trial check before you stop. It lists each value that is not on
  the lines its record's Source names. Correct the value from its line, add the line the value
  is on to the Source, or take the value out, until it lists none.
- Where the files use another word for a list's value, such as SECRET for Classified, take the
  list's value and write the files' word in cmdb\trial\findings.md.
- Leave out a value the files do not state. Do not invent one.
- Where a document should give a value and does not, ask for it: in an answer, add a question
  under "questions", as the prompt shows, for the team that keeps the record.
- Write no program or script. Use the cm cmdb commands below.
- Change cmdb\model\schema-structure.json or cmdb\model\schema-attributes.json only when the CM
  Lead decides a change, and then run `cm cmdb model check`.

## Commands You Run

- `cm cmdb --help`: the CMDB module's commands, and `cm cmdb <command> --help` for each one.
- `cm cmdb model describe --types <type>... --out cmdb\trial\types.md`: the page of the types
  a draft covers.
- `cm cmdb trial text`: the text of each file in cmdb\trial\files, with its line numbers.
- `cm cmdb trial check`: each value in cmdb\trial\data that is not on the lines its Source names.
- `cm cmdb records check --from cmdb\trial\data`: the faults in the draft.
- `cm cmdb trial gaps --from cmdb\trial\data --types <type>...`: the attributes no draft record
  states.
- `cm cmdb model check`: the faults in the schema files after a change.

## Commands You Do Not Run

These are the CM Lead's. Where one is the next step, name it and stop.

- `cm cmdb workbooks write` and `cm cmdb workbooks read`, which make the workbook and write the data
  files.
- `cm cmdb trial tables` and `cm cmdb trial rows`, which write the map of the tables and the records
  it gives.
- `cm cmdb trial prompt` and `cm cmdb trial take`, which write a document's prompt and take your
  answer into cmdb\trial\data.
- `cm cmdb records load`, `cm cmdb tables apply`, `cm cmdb sets amend`, `cm cmdb cutover record`,
  `cm cmdb rebuild`, and each other command that reaches the database.
