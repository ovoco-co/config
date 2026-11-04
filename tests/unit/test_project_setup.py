"""The project setup: the items the settings file needs, their comparison, and the writes."""

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from cmkit import settings
from cmkit.project import setup
from cmkit.project.setup import Item, Kind, Process

BASE = (
    '[workspace]\nname = "Demo"\nnetwork = "office"\n'
    '[work_tracking]\ncollection = "http://server/Collection"\nproject = "Demo"\n'
)
GROUP = "11111111-1111-1111-1111-111111111111"
OTHER = "22222222-2222-2222-2222-222222222222"


def _settings(tmp_path: Path, extra: str = "") -> settings.Settings:
    (tmp_path / "settings.toml").write_text(BASE + extra)
    return settings.load(tmp_path)


def _rule(state: str, group: str) -> dict[str, Any]:
    return {
        "customizationType": "custom",
        "conditions": [{"conditionType": "whenCurrentUserIsNotMemberOfGroup", "value": group}],
        "actions": [{"actionType": "disallowValue", "targetField": "System.State", "value": state}],
    }


def _kind(
    name: str,
    customization: str = "inherited",
    states: tuple[str, ...] = ("New", "Approved", "Active", "Closed", "Removed"),
    fields: tuple[str, ...] = (),
    rules: tuple[dict[str, Any], ...] = (),
) -> Kind:
    reference = f"Demo.{name}" if customization != "system" else f"Microsoft.{name}"
    return Kind(reference, name, customization, states, fields, rules)


def _process(*kinds: Kind, group: str | None = GROUP, fields: tuple[str, ...] = ()) -> Process:
    return Process(
        "process-id",
        "Demo Agile",
        "inherited",
        ("Demo", "Other"),
        kinds,
        fields,
        group,
        {GROUP: "[Demo]\\Product Owners", OTHER: "[Demo]\\Feature Approvers"},
        "Demo",
    )


def _ready() -> tuple[Kind, Kind]:
    return (
        _kind("Feature", rules=(_rule("Approved", GROUP),)),
        _kind("Bug", rules=(_rule("Approved", GROUP),)),
    )


def test_the_items_are_the_types_states_and_rules_the_defaults_need(tmp_path: Path) -> None:
    items = setup.needed(_settings(tmp_path))
    assert items == [
        Item(setup.TYPE, "Feature", "Feature"),
        Item(setup.TYPE, "Bug", "Bug"),
        Item(setup.STATE, "Feature", "Approved", "Proposed"),
        Item(setup.STATE, "Feature", "Removed", "Removed"),
        Item(setup.STATE, "Bug", "Approved", "Proposed"),
        Item(setup.STATE, "Bug", "Removed", "Removed"),
        Item(setup.RULE, "Feature", "Approved", group="Product Owners"),
        Item(setup.RULE, "Bug", "Approved", group="Product Owners"),
    ]


def test_the_items_take_the_fields_and_service_types_the_settings_file_names(
    tmp_path: Path,
) -> None:
    items = setup.needed(
        _settings(
            tmp_path,
            'design_document_field = "Custom.DesignDocument"\napprover_group = "Owners"\n'
            '[intake]\nexport_type = "CR"\nnumber_field = "Number"\nreference_field = "Ref"\n'
            '[intake.fields]\n"Number" = "Custom.FormalNumber"\n'
            '[atc]\nrequirement_field = "Custom.RequirementIDs"\n'
            '[service]\nrequest_type = "Service Request"\nchange_type = "Service Change"\n'
            'service_field = "Custom.Service"\nchange_field = "Custom.ChangedService"\n',
        )
    )
    assert Item(setup.TYPE, "Service Request", "Service Request") in items
    assert Item(setup.STATE, "Service Change", "Approved", "Proposed") in items
    assert Item(setup.STATE, "Service Request", "Approved", "Proposed") not in items
    assert [i for i in items if i.kind == setup.FIELD] == [
        Item(setup.FIELD, "Feature", "Custom.FormalNumber"),
        Item(setup.FIELD, "Feature", "Custom.DesignDocument"),
        Item(setup.FIELD, "Feature", "Custom.RequirementIDs"),
        Item(setup.FIELD, "Service Request", "Custom.Service"),
        Item(setup.FIELD, "Service Change", "Custom.ChangedService"),
    ]
    assert Item(setup.RULE, "Service Change", "Approved", group="Owners") in items


def test_a_process_with_every_item_reads_each_present(tmp_path: Path) -> None:
    results = setup.compare(setup.needed(_settings(tmp_path)), _process(*_ready()))
    assert {r.result for r in results} == {setup.PRESENT}


def test_a_state_named_with_other_capital_letters_is_present(tmp_path: Path) -> None:
    feature, bug = _ready()
    lower = Kind(
        feature.reference, "Feature", "inherited", ("approved", "removed"), (), feature.rules
    )
    results = setup.compare(setup.needed(_settings(tmp_path)), _process(lower, bug))
    assert {r.result for r in results} == {setup.PRESENT}


def test_a_missing_state_is_absent_and_can_be_added(tmp_path: Path) -> None:
    feature, bug = _ready()
    bare = Kind(feature.reference, "Feature", "inherited", ("New", "Removed"), (), feature.rules)
    results = setup.compare(setup.needed(_settings(tmp_path)), _process(bare, bug))
    absent = [r for r in results if r.result == setup.ABSENT]
    assert [(r.item.name, r.item.type, r.addable) for r in absent] == [
        ("Approved", "Feature", True)
    ]


def test_a_missing_type_is_absent_with_its_states_and_rule(tmp_path: Path) -> None:
    feature, _ = _ready()
    results = setup.compare(setup.needed(_settings(tmp_path)), _process(feature))
    absent = [(r.item.kind, r.item.name) for r in results if r.result == setup.ABSENT]
    assert absent == [
        (setup.TYPE, "Bug"),
        (setup.STATE, "Approved"),
        (setup.STATE, "Removed"),
        (setup.RULE, "Approved"),
    ]


def test_a_custom_field_the_collection_lacks_is_absent_and_can_be_made(tmp_path: Path) -> None:
    found = _settings(tmp_path, 'design_document_field = "Custom.DesignDocument"\n')
    results = setup.compare(setup.needed(found), _process(*_ready()))
    field = next(r for r in results if r.item.kind == setup.FIELD)
    assert (field.result, field.addable, field.detail) == (
        setup.ABSENT,
        True,
        "the kit makes the text field DesignDocument",
    )


def test_a_field_the_collection_has_is_absent_on_the_type_and_can_be_added(
    tmp_path: Path,
) -> None:
    found = _settings(tmp_path, 'design_document_field = "Custom.DesignDocument"\n')
    process = _process(*_ready(), fields=("Custom.DesignDocument",))
    field = next(
        r for r in setup.compare(setup.needed(found), process) if r.item.kind == setup.FIELD
    )
    assert (field.result, field.addable, field.detail) == (setup.ABSENT, True, "")


def test_a_field_of_the_servers_own_is_absent_and_not_added(tmp_path: Path) -> None:
    found = _settings(tmp_path, 'design_document_field = "Microsoft.VSTS.Common.Design"\n')
    field = next(
        r
        for r in setup.compare(setup.needed(found), _process(*_ready()))
        if r.item.kind == setup.FIELD
    )
    assert (field.result, field.addable) == (setup.ABSENT, False)
    assert field.detail == "a field of the server's own; the kit adds none"


def test_a_field_on_the_type_is_present(tmp_path: Path) -> None:
    found = _settings(tmp_path, 'design_document_field = "Custom.DesignDocument"\n')
    feature, bug = _ready()
    with_field = Kind(
        feature.reference,
        "Feature",
        "inherited",
        feature.states,
        ("custom.designdocument",),
        feature.rules,
    )
    results = setup.compare(setup.needed(found), _process(with_field, bug))
    assert {r.result for r in results} == {setup.PRESENT}


def test_a_rule_naming_another_group_is_different(tmp_path: Path) -> None:
    _, bug = _ready()
    feature = _kind("Feature", rules=(_rule("Approved", OTHER),))
    results = setup.compare(setup.needed(_settings(tmp_path)), _process(feature, bug))
    rule = next(r for r in results if r.item.kind == setup.RULE and r.item.type == "Feature")
    assert (rule.result, rule.addable) == (setup.DIFFERENT, False)
    assert rule.detail == (
        "restricts Approved to [Demo]\\Feature Approvers; the approver group is Product Owners"
    )


def test_a_rule_whose_group_the_server_lacks_is_absent_and_not_added(tmp_path: Path) -> None:
    feature = _kind("Feature")
    bug = _kind("Bug")
    results = setup.compare(setup.needed(_settings(tmp_path)), _process(feature, bug, group=None))
    rule = next(r for r in results if r.item.kind == setup.RULE)
    assert (rule.result, rule.addable) == (setup.ABSENT, False)
    assert rule.detail == "make the group [Demo]\\Product Owners first"


def test_the_writes_copy_a_type_the_process_takes_unchanged_before_changing_it(
    tmp_path: Path,
) -> None:
    feature, _ = _ready()
    bug = _kind("Bug", customization="system", states=("New", "Active", "Closed"))
    process = _process(feature, bug)
    results = setup.compare(setup.needed(_settings(tmp_path)), process)
    assert [(s.action, s.type, s.name) for s in setup.steps(results, process)] == [
        (setup.COPY, "Bug", "Microsoft.Bug"),
        (setup.ADD_STATE, "Bug", "Approved"),
        (setup.ADD_STATE, "Bug", "Removed"),
        (setup.ADD_RULE, "Bug", "Approved"),
    ]


def test_the_writes_make_a_type_then_its_states_fields_and_rule(tmp_path: Path) -> None:
    found = _settings(
        tmp_path,
        '[service]\nrequest_type = "Feature"\nchange_type = "Service Change"\n'
        'service_field = "Custom.Service"\nchange_field = "Custom.ChangedService"\n',
    )
    process = _process(*_ready(), fields=("Custom.Service",))
    results = setup.compare(setup.needed(found), process)
    assert [(s.action, s.type, s.name) for s in setup.steps(results, process)] == [
        (setup.MAKE_TYPE, "Service Change", "Service Change"),
        (setup.ADD_STATE, "Service Change", "Approved"),
        (setup.ADD_STATE, "Service Change", "Removed"),
        (setup.ADD_FIELD, "Feature", "Custom.Service"),
        (setup.MAKE_FIELD, "Service Change", "Custom.ChangedService"),
        (setup.ADD_FIELD, "Service Change", "Custom.ChangedService"),
        (setup.ADD_RULE, "Service Change", "Approved"),
    ]


def test_no_write_is_planned_for_a_present_or_different_item(tmp_path: Path) -> None:
    _, bug = _ready()
    feature = _kind("Feature", rules=(_rule("Approved", OTHER),))
    process = _process(feature, bug)
    assert setup.steps(setup.compare(setup.needed(_settings(tmp_path)), process), process) == []


class Writer:
    """A writer that records each call and gives each new type a reference name."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, ...]] = []

    def copy_type(self, process: str, parent: str) -> str:
        self.calls.append(("copy", process, parent))
        return "Demo.Copied"

    def make_type(self, process: str, name: str) -> str:
        self.calls.append(("make type", process, name))
        return "Demo.Made"

    def add_state(self, process: str, kind: str, name: str, category: str) -> None:
        self.calls.append(("state", kind, name, category))

    def make_field(self, name: str, reference: str) -> None:
        self.calls.append(("make field", name, reference))

    def add_field(self, process: str, kind: str, reference: str) -> None:
        self.calls.append(("field", kind, reference))

    def add_rule(self, process: str, kind: str, state: str, group: str) -> None:
        self.calls.append(("rule", kind, state, group))

    def layout(self, process: str, kind: str) -> dict[str, Any]:
        self.calls.append(("layout", kind))
        return {"pages": [{"id": "p", "sections": [{"id": "s", "groups": []}]}]}

    def add_form_group(self, process: str, kind: str, page: str, section: str, label: str) -> str:
        self.calls.append(("group", kind, page, section, label))
        return "g"

    def add_control(self, process: str, kind: str, group: str, reference: str) -> None:
        self.calls.append(("control", kind, group, reference))

    def add_html_group(
        self, process: str, kind: str, page: str, section: str, reference: str
    ) -> None:
        self.calls.append(("html group", kind, page, section, reference))


def test_apply_puts_an_html_field_in_a_form_group_of_its_own(tmp_path: Path) -> None:
    fix = "Microsoft.VSTS.CMMI.ProposedFix"
    feature, bug = _ready()
    process = dataclasses.replace(
        _process(feature, bug, fields=(fix,)), html_fields=(fix.casefold(),)
    )
    writer = Writer()
    setup.apply([setup.Step(setup.ADD_FIELD, "Bug", fix)], process, writer)
    assert writer.calls == [
        ("field", "Demo.Bug", fix),
        ("layout", "Demo.Bug"),
        ("html group", "Demo.Bug", "p", "s", fix),
    ]


def test_apply_sends_each_step_to_the_type_the_process_has_or_was_given(tmp_path: Path) -> None:
    feature, _ = _ready()
    bug = _kind("Bug", customization="system", states=("New", "Active", "Closed", "Removed"))
    found = _settings(
        tmp_path,
        '[service]\nrequest_type = "Feature"\nchange_type = "Service Change"\n'
        'service_field = "Custom.Service"\nchange_field = "Custom.ChangedService"\n',
    )
    process = _process(feature, bug)
    writer = Writer()
    done = setup.apply(
        setup.steps(setup.compare(setup.needed(found), process), process), process, writer
    )
    assert writer.calls == [
        ("copy", "process-id", "Microsoft.Bug"),
        ("make type", "process-id", "Service Change"),
        ("state", "Demo.Copied", "Approved", "Proposed"),
        ("state", "Demo.Made", "Approved", "Proposed"),
        ("state", "Demo.Made", "Removed", "Removed"),
        ("make field", "Service", "Custom.Service"),
        ("field", "Demo.Feature", "Custom.Service"),
        ("layout", "Demo.Feature"),
        ("group", "Demo.Feature", "p", "s", "Configuration management"),
        ("control", "Demo.Feature", "g", "Custom.Service"),
        ("make field", "ChangedService", "Custom.ChangedService"),
        ("field", "Demo.Made", "Custom.ChangedService"),
        ("layout", "Demo.Made"),
        ("group", "Demo.Made", "p", "s", "Configuration management"),
        ("control", "Demo.Made", "g", "Custom.ChangedService"),
        ("rule", "Demo.Copied", "Approved", GROUP),
        ("rule", "Demo.Made", "Approved", GROUP),
    ]
    assert len(done) == 11


def test_apply_puts_two_fields_of_one_type_in_one_form_group(tmp_path: Path) -> None:
    found = _settings(
        tmp_path,
        'design_document_field = "Custom.DesignDocument"\n'
        '[atc]\nrequirement_field = "Custom.RequirementIDs"\n',
    )
    process = _process(*_ready())
    writer = Writer()
    setup.apply(setup.steps(setup.compare(setup.needed(found), process), process), process, writer)
    assert [c for c in writer.calls if c[0] in ("layout", "group", "control")] == [
        ("layout", "Demo.Feature"),
        ("group", "Demo.Feature", "p", "s", "Configuration management"),
        ("control", "Demo.Feature", "g", "Custom.DesignDocument"),
        ("control", "Demo.Feature", "g", "Custom.RequirementIDs"),
    ]


def test_the_marked_results_read_added_for_each_item_written(tmp_path: Path) -> None:
    feature, bug = _ready()
    bare = Kind(feature.reference, "Feature", "inherited", ("New", "Removed"), (), feature.rules)
    process = _process(bare, bug)
    results = setup.compare(setup.needed(_settings(tmp_path)), process)
    done = setup.apply(setup.steps(results, process), process, Writer())
    marked = setup.mark(results, done)
    assert [(r.item.name, r.result) for r in marked if r.item.type == "Feature"][:3] == [
        ("Feature", setup.PRESENT),
        ("Approved", setup.ADDED),
        ("Removed", setup.PRESENT),
    ]
    assert setup.exit_code(marked) == 0


@pytest.mark.parametrize(
    ("result", "code"),
    [(setup.PRESENT, 0), (setup.ADDED, 0), (setup.ABSENT, 1), (setup.DIFFERENT, 1)],
)
def test_the_exit_code_is_1_while_an_item_is_absent_or_different(result: str, code: int) -> None:
    row = setup.Result(Item(setup.TYPE, "Bug", "Bug"), result, "", False)
    assert setup.exit_code([row]) == code


def test_a_system_process_is_refused_with_its_name() -> None:
    process = Process("id", "Agile", "system", ("Demo",), (), (), GROUP, {}, "Demo")
    with pytest.raises(setup.SystemProcess, match="Agile"):
        setup.refuse_system(process)


def test_the_form_place_is_the_cm_group_where_the_layout_has_it() -> None:
    layout = {
        "pages": [
            {
                "id": "page",
                "sections": [
                    {"id": "s1", "groups": [{"id": "g1", "label": "Details"}]},
                    {"id": "s2", "groups": [{"id": "g2", "label": "Configuration management"}]},
                ],
            }
        ]
    }
    assert setup.form_place(layout) == ("page", "s1", "g2")


def test_the_form_place_names_no_group_where_the_layout_lacks_it() -> None:
    layout = {"pages": [{"id": "page", "sections": [{"id": "s1", "groups": []}]}]}
    assert setup.form_place(layout) == ("page", "s1", None)


class Reader:
    """A server with a process of a Feature and a system Bug, and the approver group."""

    def __init__(self) -> None:
        self.read_types: list[str] = []

    def project_process(self, project: str) -> str:
        return "process-id"

    def process(self, process: str) -> dict[str, Any]:
        return {
            "name": "Demo Agile",
            "customizationType": "inherited",
            "projects": [{"name": "Demo"}, {"name": "Other"}],
        }

    def process_types(self, process: str) -> list[dict[str, Any]]:
        return [
            {"referenceName": "Demo.Feature", "name": "Feature", "customization": "inherited"},
            {"referenceName": "Microsoft.Bug", "name": "Bug", "customization": "system"},
            {"referenceName": "Microsoft.Epic", "name": "Epic", "customization": "system"},
        ]

    def process_states(self, process: str, kind: str) -> list[dict[str, Any]]:
        self.read_types.append(kind)
        return [{"name": "New"}, {"name": "Approved"}]

    def process_fields(self, process: str, kind: str) -> list[dict[str, Any]]:
        return [{"referenceName": "System.Title"}]

    def process_rules(self, process: str, kind: str) -> list[dict[str, Any]]:
        return [_rule("Approved", OTHER)] if kind == "Demo.Feature" else []

    def fields(self) -> list[dict[str, Any]]:
        return [
            {"referenceName": "System.Title", "type": "string"},
            {"referenceName": "Custom.Design", "type": "html"},
        ]

    def group_id(self, project: str, group: str) -> str | None:
        return GROUP if group == "Product Owners" else None

    def identity_names(self, ids: list[str]) -> dict[str, str]:
        return {OTHER: "[Demo]\\Feature Approvers"} if OTHER in ids else {}


def test_the_read_gives_the_process_with_the_types_the_items_name(tmp_path: Path) -> None:
    reader = Reader()
    process = setup.read(_settings(tmp_path), reader)
    assert (process.id, process.name, process.customization, process.projects) == (
        "process-id",
        "Demo Agile",
        "inherited",
        ("Demo", "Other"),
    )
    assert [(k.name, k.customization, k.states) for k in process.types] == [
        ("Feature", "inherited", ("New", "Approved")),
        ("Bug", "system", ("New", "Approved")),
    ]
    assert reader.read_types == ["Demo.Feature", "Microsoft.Bug"]
    assert (process.fields, process.group, process.project) == (
        ("System.Title", "Custom.Design"),
        GROUP,
        "Demo",
    )
    assert process.group_names == {OTHER: "[Demo]\\Feature Approvers"}
    assert process.html_fields == ("custom.design",)


def test_a_program_that_writes_its_svd_gets_the_problem_fields_on_the_bug_and_the_feature(
    tmp_path: Path,
) -> None:
    items = setup.needed(_settings(tmp_path, '[svd]\nsections_folder = "svd"\n'))
    assert Item(setup.FIELD, "Bug", "Microsoft.VSTS.CMMI.ProposedFix") in items
    assert Item(setup.FIELD, "Feature", "Custom.Workaround") in items
