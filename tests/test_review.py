"""Keep the manual walkthrough's local links and named Python bookmarks live."""
import ast
from pathlib import Path
import re
import unittest


class ReviewTests(unittest.TestCase):
    def test_review_bookmarks(self):
        """Resolve each link from the review file and walk qualified symbols by AST."""
        docs = Path(__file__).resolve().parents[1] / "docs"
        for filename in ("phase-1-review.md", "phase-2-review.md", "phase-3-review.md", "phase-4-review.md"):
            self.check_review(docs / filename)

    def check_review(self, review):
        """Verify repository-relative targets, heading fragments and qualified Python names."""
        for label, target in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", review.read_text(encoding="utf-8")):
            with self.subTest(target=target, label=label):
                link, _, anchor = target.partition("#")
                path = review.parent / link
                self.assertTrue(path.is_file())
                if anchor:
                    headings = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)
                    slugs = [re.sub(r"[^\w -]", "", text.lower()).replace(" ", "-")
                             for text in headings]
                    self.assertIn(anchor, slugs)
                if label.startswith("`") and path.suffix == ".py":
                    body = ast.parse(path.read_text(encoding="utf-8")).body
                    for name in label.strip("`").split("."):
                        names = {node.name: node for node in body
                                 if isinstance(node, (ast.ClassDef, ast.FunctionDef))}
                        self.assertIn(name, names)
                        body = names[name].body
