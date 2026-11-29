"""Compute reversible drag previews in world coordinates using the editor's join rules."""
from dataclasses import dataclass

from .model import Layout, Part, Point


CAPTURE_PIXELS = {"Low": 6, "Standard": 14, "High": 26}


@dataclass(frozen=True)
class Placement:
    original: Layout
    result: Layout
    outlines: tuple[Part, ...]
    candidates: tuple[Point, ...]

    @property
    def joints(self):
        """Only the joints that release would add to the original layout."""
        return self.result.joints[len(self.original.joints):]


def preview(editor, article, index, point, radius, moving_id=None):
    """Anchor the dragged connector to the pointer or the best eligible target.

    A fresh draft keeps the live history untouched. After primary alignment,
    only coincident opposing ends across the two joined groups can close a loop.
    A radius of None disables both kinds of automatic joint.
    """
    draft = editor.draft()
    moving = editor._component(moving_id) if moving_id is not None else set()
    targets = [] if radius is None else [
        ref for ref in editor.drop_targets(article, point, radius, index) if ref[0] not in moving
    ]
    if moving_id is None:
        if targets:
            key = draft.attach(article, index, targets[0])
        else:
            dx, dy = editor.definitions[article].connectors[index]
            key = draft.place(article, (point[0] - dx, point[1] - dy))
        moving = {key}
    else:
        part = editor.part(moving_id)
        if targets:
            draft.connect((moving_id, index), targets[0])
        else:
            x, y = part.connectors[index]
            draft.transform(moving_id, (part.center[0]+point[0]-x, part.center[1]+point[1]-y),
                            part.degrees)

    if targets:
        fixed_group = editor._component(targets[0][0])
        occupied = draft.occupied()
        for key in sorted(moving):
            for end in range(len(draft.part(key).connectors)):
                if (key, end) in occupied:
                    continue
                # join_targets applies the stricter gap and heading checks inside a component.
                choices = sorted((part.id, i) for part, i in draft.join_targets((key, end))
                                 if part.id in fixed_group)
                if choices:
                    draft.join_aligned((key, end), choices[0])
                    occupied = draft.occupied()
    return Placement(editor.plan, draft.plan, tuple(draft.part(k) for k in sorted(moving)),
                     tuple(editor.part(k).connectors[i] for k, i in targets))
