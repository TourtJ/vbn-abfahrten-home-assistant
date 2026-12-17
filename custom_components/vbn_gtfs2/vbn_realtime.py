"""Match local VBN departures against GTFS-Realtime stop updates."""

from datetime import datetime, timedelta, timezone


def local_stop_prediction(
    entities, trip_id, trip_short_name, stop_id, stop_sequence, service_date,
    planned, now
):
    """Return a predicted departure, its source and the estimated stop gap."""
    direct = None
    estimated = None
    for entity in entities:
        update = entity.get("trip_update")
        if not update:
            continue
        start_date = update["trip"].get("start_date")
        if start_date and service_date and start_date != service_date:
            continue
        feed_trip_id = update["trip"].get("trip_id")
        exact_trip = bool(feed_trip_id) and feed_trip_id == trip_id
        if not exact_trip and (
            not trip_short_name or entity.get("id") != trip_short_name
        ):
            continue

        for stop in update["stop_time_update"]:
            sequence = stop.get("stop_sequence")
            has_sequence = isinstance(sequence, int) and sequence > 0
            same_sequence = has_sequence and sequence == stop_sequence
            same_stop = stop.get("stop_id") == stop_id and (
                not has_sequence or not stop_sequence or same_sequence
            )
            arrival = stop.get("arrival") or {}
            departure = stop.get("departure") or {}
            timestamp = departure.get("time") or arrival.get("time")
            delay = departure.get("delay", arrival.get("delay"))

            if same_stop or (exact_trip and same_sequence):
                if timestamp:
                    prediction = datetime.fromtimestamp(timestamp, timezone.utc)
                elif delay is not None:
                    prediction = planned + timedelta(seconds=delay)
                else:
                    continue
                direct = prediction
                continue

            if exact_trip and has_sequence and stop_sequence and delay is not None:
                gap = stop_sequence - sequence
                if 0 < gap <= 8 and (estimated is None or gap < estimated[1]):
                    estimated = (planned + timedelta(seconds=delay), gap)

    if direct is not None:
        return direct, "direct", None
    if estimated is not None:
        prediction, gap = estimated
        if now <= prediction <= now + timedelta(minutes=30):
            return prediction, "estimated", gap
    return None, "none", None
