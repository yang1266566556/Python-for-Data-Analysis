"""Synthetic temporal-graph fixtures; never exported as research data."""
import itertools
import unittest
from datetime import datetime, timedelta

from stage1d_routes import TemporalGraph


def leg(train, source, target, departure, minutes, origin="2026-11-18"):
    d = datetime.fromisoformat(departure)
    return dict(train_no=train, train_code=train, origin_service_date=origin,
                from_code=source, to_code=target, from_name=source, to_name=target,
                from_dictionary_city=source, to_dictionary_city=target,
                departure_at=d.isoformat(), arrival_at=(d+timedelta(minutes=minutes)).isoformat(),
                duration_min=minutes, edge_id="TEST_ONLY", raw_file="SYNTHETIC_NOT_RESEARCH_DATA", raw_row_index=0)


def graph(rows, threshold=60):
    return TemporalGraph(rows, "2026-11-18", threshold, "2026-11-23T00:00:00+08:00")


class TimetableRouteTest(unittest.TestCase):
    def best(self, g, origin, destination):
        dist, parent = g.shortest(origin)
        terminal = min(((dist[n], n) for n, _ in g.arrs_by_city[destination]), default=(float("inf"), None))
        if terminal[0] == float("inf"):
            return None
        path, elapsed, waits = g.itinerary(terminal[1], parent)
        self.assertEqual(terminal[0], elapsed)
        return elapsed, waits, path

    def test_no_buffer_after_final_arrival(self):
        g = graph([leg("A", "X", "Y", "2026-11-18T08:00:00+08:00", 60)], 90)
        self.assertEqual(self.best(g, "X", "Y")[:2], (60, 0))

    def test_wait_once_and_transfer_threshold(self):
        rows = [leg("A", "X", "Y", "2026-11-18T08:00:00+08:00", 60),
                leg("B", "Y", "Z", "2026-11-18T10:00:00+08:00", 30)]
        self.assertEqual(self.best(graph(rows, 60), "X", "Z")[:2], (150, 60))
        self.assertIsNone(self.best(graph(rows, 90), "X", "Z"))

    def test_same_service_can_continue_before_buffer(self):
        rows = [leg("A", "X", "Y", "2026-11-18T08:00:00+08:00", 60),
                leg("A", "Y", "Z", "2026-11-18T09:05:00+08:00", 30)]
        self.assertEqual(self.best(graph(rows, 90), "X", "Z")[:2], (95, 5))
        rows[1]["origin_service_date"] = "2026-11-17"
        self.assertIsNone(self.best(graph(rows, 90), "X", "Z"))

    def test_actual_station_codes_no_free_city_transfer(self):
        rows = [leg("A", "X", "Y1", "2026-11-18T08:00:00+08:00", 60),
                leg("B", "Y2", "Z", "2026-11-18T12:00:00+08:00", 30)]
        self.assertIsNone(self.best(graph(rows), "X", "Z"))

    def test_multi_source_minimizes_elapsed_not_earliest_arrival(self):
        rows = [leg("A", "X", "Z", "2026-11-18T08:00:00+08:00", 120),
                leg("B", "X", "Z", "2026-11-18T14:00:00+08:00", 30)]
        self.assertEqual(self.best(graph(rows), "X", "Z")[0], 30)

    def test_next_day_departures_are_not_initial_seeds(self):
        rows = [leg("A", "X", "Y", "2026-11-18T22:00:00+08:00", 60),
                leg("B", "Y", "Z", "2026-11-19T01:00:00+08:00", 30),
                leg("C", "X", "Z", "2026-11-19T08:00:00+08:00", 5)]
        self.assertEqual(self.best(graph(rows), "X", "Z")[:2], (210, 120))

    def test_agrees_with_exhaustive_enumeration_on_small_fixture(self):
        rows = [leg("A", "X", "Y", "2026-11-18T08:00:00+08:00", 40),
                leg("B", "Y", "Z", "2026-11-18T09:30:00+08:00", 20),
                leg("A", "Y", "Z", "2026-11-18T08:45:00+08:00", 50),
                leg("D", "X", "Z", "2026-11-18T10:00:00+08:00", 100),
                leg("E", "Z", "W", "2026-11-18T12:00:00+08:00", 20)]
        for threshold in (30, 60, 90):
            possible = []
            for size in range(1, len(rows)+1):
                for indices in itertools.permutations(range(len(rows)), size):
                    path = [rows[i] for i in indices]
                    if path[0]["from_code"] != "X" or path[-1]["to_code"] != "W":
                        continue
                    feasible = True
                    for a,b in zip(path,path[1:]):
                        same = (a["train_no"],a["origin_service_date"]) == (b["train_no"],b["origin_service_date"])
                        wait = (datetime.fromisoformat(b["departure_at"])-datetime.fromisoformat(a["arrival_at"])).total_seconds()/60
                        feasible &= a["to_code"] == b["from_code"] and wait >= (0 if same else threshold)
                    if feasible:
                        possible.append((datetime.fromisoformat(path[-1]["arrival_at"])-datetime.fromisoformat(path[0]["departure_at"])).total_seconds()/60)
            self.assertEqual(self.best(graph(rows,threshold),"X","W")[0], min(possible))


if __name__ == "__main__":
    unittest.main()
