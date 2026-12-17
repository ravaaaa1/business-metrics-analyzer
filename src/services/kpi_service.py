from decimal import Decimal


def calculate_metrics(revenue, cost, orders):
    zero = Decimal("0.00")
    return {
        "revenue": revenue,
        "cost": cost,
        "profitability": ((revenue-cost)*100/revenue if revenue else zero).quantize(zero),
        "avg_check": (revenue/orders if orders else zero).quantize(zero),
    }


class KpiService:
    def __init__(self, uow):
        self.uow = uow

    def calculate_for_month(self, month):
        with self.uow as u:
            metrics = calculate_metrics(*u.sales.totals(month))
            for name, value in metrics.items():
                u.kpi.upsert(month, name, value)
            return metrics
