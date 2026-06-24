import sys
from pathlib import Path

import pytest

# The example script lives outside the import package; add it to the path so the
# smoke test can guarantee the documented entry point keeps working.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))

from generate_samples import build_documents  # noqa: E402

from py_doc import Form  # noqa: E402


@pytest.mark.parametrize("name", ["rechnung", "angebot", "vertrag", "zahlungserinnerung"])
def test_example_documents_render_both_forms(name):
    document = build_documents()[name]
    for form in (Form.A, Form.B):
        pdf = document.render(form)
        assert pdf.startswith(b"%PDF")
        assert len(pdf) > 1000
