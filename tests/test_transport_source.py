"""Regressionstest fuer den HTTP-422-Fehler der Version 0.1.1 (auf dem Pi gemessen).
FastAPI ist in der Entwicklungsumgebung nicht installiert; der Fehler entstand durch verzoegerte Annotationen in
backend/app/main.py. Dieser Test sichert die Ursache auf Quelltext-Ebene; den echten Lauf macht scripts/smoke_api.py (CI-Job api-transport)."""
import os
import re
import unittest

MAIN = os.path.join(os.path.dirname(__file__), "..", "backend", "app", "main.py")


class TransportSourceTest(unittest.TestCase):
    def test_no_postponed_annotations_in_main(self):
        src = open(MAIN, encoding="utf-8").read()
        code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("#"))
        self.assertIsNone(re.search(r"^\s*from __future__ import annotations", code, re.M),
                          "FastAPI-Endpunkte brauchen echte (nicht verzoegerte) Annotationen: sonst HTTP 422")

    def test_request_types_are_imported_before_endpoints(self):
        src = open(MAIN, encoding="utf-8").read()
        self.assertLess(src.index("from fastapi import FastAPI, Request, WebSocket"), src.index("async def api("))


if __name__ == "__main__":
    unittest.main()
