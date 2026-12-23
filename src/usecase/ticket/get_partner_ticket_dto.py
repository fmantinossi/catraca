from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GetPartnerTicketInput:
    ticket_id: str
