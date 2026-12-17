from datetime import datetime, timedelta, timezone
import unittest

from custom_components.vbn_gtfs2.cutover import _has_upcoming_departure


NOW = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)


class CutoverReadinessTest(unittest.TestCase):
    def test_requires_an_upcoming_departure(self):
        past = (NOW - timedelta(minutes=2)).isoformat()
        self.assertFalse(_has_upcoming_departure([], NOW))
        self.assertFalse(_has_upcoming_departure([{"departure_datetime": past}], NOW))
        self.assertTrue(_has_upcoming_departure([{"departure_datetime": NOW}], NOW))

    def test_realtime_prediction_takes_priority_over_plan(self):
        past = NOW - timedelta(minutes=2)
        future = NOW + timedelta(minutes=2)
        self.assertFalse(_has_upcoming_departure([{
            "departure_datetime": future,
            "departure_realtime_datetime": past,
        }], NOW))
        self.assertTrue(_has_upcoming_departure([{
            "departure_datetime": past,
            "departure_realtime_datetime": future.isoformat(),
        }], NOW))
        self.assertTrue(_has_upcoming_departure([{
            "departure_datetime": future,
            "departure_realtime_datetime": "-",
        }], NOW))
