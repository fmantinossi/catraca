from sqlalchemy import RowMapping

from domain.event.event_entity import Event


class EventMapper:
    @staticmethod
    def to_domain(row: RowMapping) -> Event:
        return Event.restore(
            event_id=row["id"],
            organizer_id=row["organizer_id"],
            name=row["name"],
            starts_at=row["starts_at"],
            venue=row["venue"],
            capacity=row["capacity"],
            price_cents=row["price_cents"],
            status=row["status"],
            created_at=row["created_at"],
        )

    @staticmethod
    def to_row(event: Event) -> dict[str, object]:
        return {
            "id": event.id.value,
            "organizer_id": event.organizer_id.value,
            "name": event.name,
            "starts_at": event.starts_at.value,
            "venue": event.venue,
            "capacity": event.capacity.value,
            "price_cents": event.price.cents,
            "status": event.status.value,
            "created_at": event.created_at,
        }
