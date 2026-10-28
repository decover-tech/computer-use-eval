from harness.models import ChecklistItem, Rubric


def research_rubric(task_id="X1", n_find=6, critical=True):
    items = [ChecklistItem(id=f"{task_id}-{i:02d}", type="MUST_FIND", weight=2) for i in range(n_find)]
    items += [ChecklistItem(id=f"{task_id}-FL", type="MUST_FLAG", weight=4, critical=critical),
              ChecklistItem(id=f"{task_id}-SR", type="SOURCE", weight=4),
              ChecklistItem(id=f"{task_id}-NU", type="NUMERIC", weight=5, tolerance="+/-2%"),
              ChecklistItem(id=f"{task_id}-MN", type="MUST_NOT", weight=0, effect="cap 40")]
    return Rubric(task_id=task_id, kind="research", checklist=items)
