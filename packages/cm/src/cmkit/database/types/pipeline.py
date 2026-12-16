"""The record types the pipeline module owns."""

from cmkit.database.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
    RecordType(
        name="gate_run",
        description="One run of the gate on the commit a build is made from, and when.",
        loader="pipeline",
        key=("id",),
        fields=(
            Field("id", "integer", "The run's number, assigned by the store. The key."),
            Field("commit_id", "text", "The commit judged."),
            Field(
                "status",
                "text",
                "The rule's status for it, then the count of flagged commits beneath it, when any.",
            ),
            Field("pull_request_id", "integer", "The pull request the rule chose, when any."),
            Field("change_id", "integer", "The change the rule found, when any."),
            Field("ran_at", "text", "When the gate ran."),
            Field("evidence", "text", "The evidence file, relative to the workspace folder."),
            Field("repository", "text", "The repository the commit was judged in."),
        ),
    ),
    RecordType(
        name="gate_step",
        description=(
            "The newest reading of the gate step in the pipeline a repository's Build policy"
            " names, on its integration branch."
        ),
        loader="pipeline",
        key=("repository",),
        fields=(
            Field("repository", "text", "The repository. The key."),
            Field(
                "reading",
                "text",
                "`present`, `absent`, or `continues on error`, as `cm pipeline policies` read it.",
            ),
            Field("detail", "text", "The pipeline and its file, or why the step is absent."),
            Field("read_at", "text", "When the server was read."),
        ),
    ),
    RecordType(
        name="atc_run",
        description="One run of ATC, as its store step recorded it in the evidence store.",
        loader="collect",
        key=("folder",),
        fields=(
            Field("folder", "text", "The run's folder under the evidence store. The key."),
            Field("repository", "text", "The repository the run examined."),
            Field("project", "text", "The project the pipeline is in."),
            Field("definition_id", "text", "The pipeline's id."),
            Field("build_id", "text", "The build's id."),
            Field("job_attempt", "integer", "The attempt of the job that produced the run."),
            Field("branch", "text", "The branch or the pull request merge ref the run examined."),
            Field("commit_hash", "text", "The commit the run examined."),
            Field("job_status", "text", "The job's status when the run was stored."),
            Field("atc_version", "text", "The ATC version that produced the run."),
            Field("stored_at", "text", "When the run was stored."),
            Field("files", "integer", "The count of evidence files the run record lists."),
            Field("collected_at", "text", "When the row was written."),
        ),
    ),
    RecordType(
        name="atc_evidence",
        description="One ATC run whose evidence the collect loaded into the store.",
        loader="collect",
        key=("folder",),
        fields=(
            Field("folder", "text", "The run's folder under the evidence store. The key."),
            Field("loaded_at", "text", "When the run's evidence was loaded."),
        ),
    ),
    RecordType(
        name="atc_verification",
        description=(
            "One record of a run's verification export. It ties a requirement to a test, with the"
            " result ATC read for it."
        ),
        loader="collect",
        key=("folder", "position"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field(
                "position", "integer", "The record's place in the export. With `folder`, the key."
            ),
            Field(
                "requirement",
                "text",
                "The requirement. Blank for a test that traces to zero requirements, or to one"
                " ATC's requirement files lack.",
            ),
            Field("test_case", "text", "The test case. Blank for a requirement zero tests verify."),
            Field(
                "procedure",
                "text",
                "The test procedure, or the result's class and name for a test ATC names zero"
                " procedures for.",
            ),
            Field("sub_case", "text", "The sub-case of the test case."),
            Field("by_hand", "integer", "1 when a person verified the requirement by hand."),
            Field("result", "text", "The test's result in ATC's words, such as PASS or FAIL."),
            Field("status", "text", "Whether the test ran, in ATC's words."),
            Field("test_type", "text", "The test type, in ATC's words."),
            Field("environment", "text", "The test environment the result came from."),
            Field("result_time", "text", "When the test ran."),
            Field("requirement_type", "text", "The requirement's level, in ATC's words."),
        ),
    ),
    RecordType(
        name="atc_design",
        description=(
            "One record of a run's design trace. It ties a requirement to a design element."
        ),
        loader="collect",
        key=("folder", "position"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field(
                "position", "integer", "The record's place in the export. With `folder`, the key."
            ),
            Field(
                "requirement",
                "text",
                "The requirement. Blank for a design element that traces to zero requirements.",
            ),
            Field("design_element", "text", "The design element."),
            Field("relation", "text", "traced, orphan, unpopulated, or derived."),
        ),
    ),
    RecordType(
        name="atc_test_total",
        description="The test counts of one test type in one run, from a test result summary.",
        loader="collect",
        key=("folder", "test_type", "name"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field("test_type", "text", "The test type, in ATC's words. ALL is the whole run."),
            Field("name", "text", "The summary's name. With `folder` and `test_type`, the key."),
            Field("tests", "integer", "The count of tests."),
            Field("passes", "integer", "The count that passed."),
            Field("failures", "integer", "The count that failed."),
            Field("disabled", "integer", "The count that were switched off."),
            Field("seconds", "text", "The seconds the tests took."),
        ),
    ),
    RecordType(
        name="atc_source_trace",
        description="One trace comment ATC found in a source file in one run.",
        loader="collect",
        key=("folder", "position"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field(
                "position", "integer", "The record's place in the export. With `folder`, the key."
            ),
            Field("requirement", "text", "The requirement the comment names."),
            Field("design_element", "text", "The design element the comment names."),
            Field(
                "file",
                "text",
                "The source file, from the top of the repository where the settings file names the"
                " sources folder.",
            ),
            Field("function", "text", "The function the comment is on."),
            Field("start_line", "integer", "The first line of the function."),
            Field("stop_line", "integer", "The last line of the function."),
            Field("status", "text", "ATC's status for the trace, such as POPULATED or ORPHAN."),
            Field("commit_hash", "text", "The commit the run examined."),
        ),
    ),
    RecordType(
        name="atc_implementation",
        description="Whether one requirement has code behind it in one run.",
        loader="collect",
        key=("folder", "requirement"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field("requirement", "text", "The requirement. With `folder`, the key."),
            Field(
                "state",
                "text",
                "implemented, for a source file of its own or of a requirement beneath it, or"
                " unimplemented.",
            ),
            Field(
                "reason",
                "text",
                "The reason ATC's files give for a requirement that zero source files implement.",
            ),
        ),
    ),
    RecordType(
        name="atc_authorship",
        description="One author of one artifact, as a run's authorship export states it.",
        loader="collect",
        key=("folder", "position"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field(
                "position", "integer", "The record's place in the export. With `folder`, the key."
            ),
            Field("artifact", "text", "The artifact, such as a requirement or a test case."),
            Field("kind", "text", "The kind of artifact, in ATC's words."),
            Field("author", "text", "The author's name."),
            Field("authored_at", "text", "When the author committed the artifact."),
            Field("commit_hash", "text", "The commit the run examined."),
        ),
    ),
    RecordType(
        name="atc_requirement_parent",
        description="One parent of one requirement in one run, with the parent's specification.",
        loader="collect",
        key=("folder", "requirement", "parent"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field("requirement", "text", "The requirement."),
            Field(
                "parent",
                "text",
                "The parent as ATC traced it. Blank for a top requirement, which traces to zero"
                " parents.",
            ),
            Field("level", "text", "The requirement's level, in ATC's words."),
            Field("verification_method", "text", "How the requirement is verified."),
            Field(
                "specification",
                "text",
                "The specification of the settings file the parent belongs to, blank when ATC"
                " leaves"
                " it out.",
            ),
        ),
    ),
    RecordType(
        name="atc_measure",
        description=(
            "One measure of one ATC run: a numeric field of a summary export, such as the code"
            " coverage summary or the traceability summary, named by the export's kind and the"
            " field's path."
        ),
        loader="collect",
        key=("folder", "kind", "part", "measure"),
        fields=(
            Field("folder", "text", "The run's folder under the evidence store."),
            Field("kind", "text", "The export's kind, such as traceability-summary."),
            Field(
                "part",
                "text",
                "The test type or the name the record gives. The empty string `''` for the export's"
                " `ALL` record and for the record named for the project.",
            ),
            Field(
                "measure",
                "text",
                "The field's path in the record, such as the orphan count, `orphan_count`.",
            ),
            Field("value", "real", "The field's value. A flag is 1 or 0."),
        ),
    ),
)
