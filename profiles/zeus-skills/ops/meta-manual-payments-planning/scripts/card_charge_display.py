"""Expose a verified Meta card charge date without changing its numeric amount."""
from datetime import datetime
import re

SPREADSHEET_ID = '1PrKBawAGgRxx1LPcjcf8U6QH4ZcJfJTn-niJ2SzCdyU'
SHEET_ID = 794137639
AMOUNT = {'type': 'NUMBER', 'pattern': '"USD" #,##0.00;"USD" -#,##0.00'}
DATE_SUFFIX = re.compile(r'" · \d{2}/\d{2}/\d{4}"$')


def enabled(contract):
    return (contract.get('spreadsheet_id'), contract.get('sheet_id')) == (SPREADSHEET_ID, SHEET_ID)


def visible_date(card):
    if card.get('status') != 'Paid':
        raise ValueError('card_charge_not_paid')
    return datetime.strptime(card['date'], '%b %d, %Y').strftime('%d/%m/%Y')


def with_charge_date(number_format, card):
    # Keep both sign sections and the currency display. Never feed a date-format
    # token to Sheets: it would reinterpret USD amounts as date serial numbers.
    current = number_format or AMOUNT
    sections = current.get('pattern', '').split(';')
    if current.get('type') != 'NUMBER' or [DATE_SUFFIX.sub('', s) for s in sections] != AMOUNT['pattern'].split(';'):
        raise ValueError('unexpected_D_amount_format')
    suffix = f'" · {visible_date(card)}"' if card else ''
    return {'type': 'NUMBER', 'pattern': ';'.join(DATE_SUFFIX.sub('', s) + suffix for s in sections)}
