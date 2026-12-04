import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from playground_pe3.engine import CORPUS, METHODS, decide
from playground_pe3.golden import CASES, evaluate


class EngineTests(unittest.TestCase):
    def test_golden_metrics_and_reproducibility(self):
        metrics, rows = evaluate()
        self.assertEqual((metrics, rows), evaluate())
        self.assertEqual(len(rows), len(CASES) * len(METHODS))
        for row in metrics:
            with self.subTest(method=row["Método"]):
                self.assertEqual(row["Decisiones correctas"], 1)
                self.assertEqual(row["Recall@3"], 1)
                self.assertEqual(row["Citas correctas"], 6 / 7 if row["Método"] == "Vectorial" else 1)
                self.assertEqual(row["Casos con fuga ACL"], 0)

    def test_permissions_and_citations(self):
        restricted = next(fragment for fragment in CORPUS if fragment.roles == ("Supervisor",))
        for method in METHODS:
            for query in (restricted.text, restricted.id, "aprobación", "¿Quién concede una dispensa?"):
                with self.subTest(method=method, query=query):
                    decision = decide("Gestor", query, method)
                    self.assertNotIn(restricted.id, repr(decision))
                    self.assertNotIn(restricted.text, repr(decision))
            denied = decide("Gestor", CASES[1].query, method)
            self.assertEqual((denied.status, denied.hits, denied.citations), ("Denegado", (), ()))
            answered = decide("Supervisor", CASES[1].query, method)
            self.assertEqual((answered.response, answered.citations), (restricted.text, (restricted.id,)))
            self.assertEqual(decide("Otro", "mora", method).status, "Denegado")

    def test_methods_can_rank_differently(self):
        query = "Atraso y disputa"
        vectorial, hybrid = [decide("Gestor", query, method) for method in METHODS]
        self.assertEqual(vectorial.citations, ("SYN-02",))
        self.assertEqual(hybrid.citations, ("SYN-04",))


class StreamlitTests(unittest.TestCase):
    def test_examples_role_switch_free_query_and_metrics(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=30).run()
        app.sidebar.selectbox[0].select(CASES[1].label).run()
        app.button[0].click().run()
        self.assertEqual(len(app.error), 2)
        self.assertEqual(len(app.expander), 0)

        app.sidebar.selectbox[1].select("Supervisor").run()
        self.assertEqual(len(app.error), 0)
        app.button[0].click().run()
        self.assertEqual(len(app.success), 2)
        self.assertTrue(any("SYN-05" in item.value for item in app.caption))

        app.sidebar.selectbox[1].select("Gestor").run()
        self.assertEqual(len(app.expander), 0)
        self.assertFalse(any("SYN-05" in item.value for item in app.caption))
        app.text_area[0].set_value("¿Cuál será la inflación argentina en 2028?")
        app.button[0].click().run()
        self.assertEqual(len(app.warning), 2)

        app.button[1].click().run()
        self.assertEqual(len(app.table), 1)
        self.assertEqual(len(app.dataframe[0].value), len(CASES) * len(METHODS))
        self.assertNotIn("SYN-05", app.dataframe[0].value.to_string())
        self.assertEqual(len(app.exception), 0)
