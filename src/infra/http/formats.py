"""Filtros dos templates: valores do dominio como aparecem na interface e nos formularios."""

from datetime import datetime

from domain.event.starts_at_vo import TIMEZONE


def brl(cents: int) -> str:
    """R$ 1.234,56"""
    reais = f"{cents // 100:,}".replace(",", ".")
    return f"R$ {reais},{cents % 100:02}"


def price_input(cents: int) -> str:
    """1234,56"""
    return f"{cents // 100},{cents % 100:02}"


def date_time(value: datetime) -> str:
    """31/12/2030 às 20:00, em Sao Paulo"""
    return value.astimezone(TIMEZONE).strftime("%d/%m/%Y às %H:%M")


def date_time_input(value: datetime) -> str:
    """Valor de <input type="datetime-local">, em Sao Paulo: StartsAt.create le de volta o mesmo."""
    return value.astimezone(TIMEZONE).strftime("%Y-%m-%dT%H:%M")
