# Style Sheet

The decisions made while writing the manual, each with its reason. `WRITING.md` gives the rules. This sheet gives the choices those rules leave open, so the next page finds each choice in one place. A writer adds a heading here when a page makes a choice another page will meet.

## Names

### CMDB Module

The configuration management database part of cm-kit is the CMDB module, not CMDB-kit. It is a module of cm-kit, kept in `cmdb`, and installed with cm-kit.

### ATC Additions

The pages call atcv1's tools the ATC additions, or the additions after a page names them in full. ATC alone means the tool the additions run.

### Configuration Management Lead

A page names the role in full on its first mention, then as the lead. A page names roles, not people.

### Change Control

The Troubleshooting page for refused commits, failed ATC runs, and stopped builds is Change Control, after the User Guide chapter it serves. A page name joins no two subjects, so Commits And Builds was refused. The User Guide chapter has the same name, as the Scheduled Checks pages share theirs, so a link says which part it opens.

### Concepts

Each kit's ideas are on its Concepts page, at the start of its User Guide folder. A chapter names its Concepts page once and explains no idea itself.

## Form

### Headings

Facts about several things of one kind go under headings, one for each thing, not in a table. A table stays only where a tool writes it from the code. Headings are added and removed without touching their neighbours, and become heading styles in Word.

### Steps

A procedure's steps are numbered, one action each, as the report How To Document Software asks. Write each as `1.`, since Markdown and Word number a list themselves, so a step added or removed leaves no number stale. A page gives no count of its steps or parts.

### Alpha And Bravo

A page names Alpha and Bravo only where wheels move from one network to the other. Everywhere else it describes the one network the work is on.

### Moved Sections

A section moved to another page keeps its words until that page is rewritten to its outline entry, so the move's diff shows only the move.
