from datetime import datetime, timedelta, timezone
import unittest

from custom_components.vbn_gtfs2.vbn_realtime import local_stop_prediction


NOW = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
PLANNED = NOW + timedelta(minutes=10)


def feed(*stops, trip_id="sample-trip", date="20261217"):
    return [{
        "id": "sample-feed-entry",
        "trip_update": {
            "trip": {"trip_id": trip_id, "start_date": date},
            "stop_time_update": list(stops),
        },
    }]


def prediction(entities):
    return local_stop_prediction(
        entities, "sample-trip", None, "sample-stop", 10, "20261217", PLANNED, NOW
    )


class LocalStopPredictionTest(unittest.TestCase):
    def test_exact_trip_and_sequence_match_different_stop_ids(self):
        stops = feed({
            "stop_id": "sample-feed-stop", "stop_sequence": 10,
            "departure": {"delay": -60}, "arrival": {"delay": 120},
        })
        self.assertEqual(prediction(stops), (PLANNED - timedelta(minutes=1), "direct", None))

    def test_closest_earlier_update_with_delay_wins(self):
        stops = feed(
            {"stop_sequence": 8, "departure": {"delay": 120}},
            {"stop_sequence": 9, "departure": {"delay": 0}},
            {"stop_sequence": 10, "departure": {}},
            {"stop_sequence": 11, "departure": {"delay": 240}},
        )
        self.assertEqual(prediction(stops), (PLANNED, "estimated", 1))

    def test_does_not_use_another_trip_or_service_day(self):
        stop = {"stop_sequence": 10, "departure": {"delay": 300}}
        self.assertEqual(
            prediction(feed(stop, trip_id="another-trip") + feed(stop, date="20261216")),
            (None, "none", None),
        )
