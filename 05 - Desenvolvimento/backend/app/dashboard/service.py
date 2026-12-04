import calendar
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.configuration.service import ConfigurationService
from app.dashboard.repository import DashboardRepository
from app.debts.repository import DebtRepository
from app.goals.service import GoalService
from app.investments.repository import InvestmentRepository
from app.repositories import FinancialRepository, RepositoryValidationError


def _rounded_ratio(numerator, denominator):
    if denominator <= 0:
        return 0
    return (numerator + denominator // 2) // denominator


def _percentage_basis_points(numerator, denominator):
    if denominator == 0:
        return None
    sign = -1 if numerator < 0 else 1
    absolute = abs(numerator)
    return sign * ((absolute * 10000 + denominator // 2) // denominator)


def _month_keys(date_from, date_to):
    year, month = date_from.year, date_from.month
    while (year, month) <= (date_to.year, date_to.month):
        yield f"{year:04d}-{month:02d}"
        if month == 12:
            year, month = year + 1, 1
        else:
            month += 1


def _previous_month_period(value):
    month_start = value.replace(day=1)
    if month_start.year == 1 and month_start.month == 1:
        return None
    previous_end = month_start - timedelta(days=1)
    return previous_end.replace(day=1), previous_end


def _format_date(value):
    return date.fromisoformat(value).strftime("%d/%m/%Y")


class DashboardService:
    def __init__(
        self,
        repository=None,
        configuration_service=None,
        investment_repository=None,
        debt_repository=None,
        financial_repository=None,
        goal_service=None,
    ):
        self.repository = repository or DashboardRepository()
        self.configuration = configuration_service or ConfigurationService()
        self.investments = investment_repository or InvestmentRepository()
        self.debts = debt_repository or DebtRepository()
        self.financial = financial_repository or FinancialRepository()
        self.goals = goal_service or GoalService(
            financial_repository=self.financial
        )

    def _today(self, user_id):
        user = self.financial.get("users", user_id, user_id)
        try:
            return datetime.now(ZoneInfo(user.get("timezone") or "UTC")).date()
        except ZoneInfoNotFoundError as error:
            raise RepositoryValidationError(
                "O fuso horário do usuário não é válido."
            ) from error

    @staticmethod
    def _period(query, today):
        raw_month = query.get("month")
        raw_from = query.get("from")
        raw_to = query.get("to")
        if raw_month not in (None, ""):
            if raw_from not in (None, "") or raw_to not in (None, ""):
                raise RepositoryValidationError(
                    "Informe o mês ou o período, não os dois."
                )
            try:
                year, month = (int(part) for part in raw_month.split("-"))
                date_from = date(year, month, 1)
            except (AttributeError, TypeError, ValueError) as error:
                raise RepositoryValidationError(
                    "O mês deve usar o formato AAAA-MM."
                ) from error
            if date_from.strftime("%Y-%m") != raw_month:
                raise RepositoryValidationError(
                    "O mês deve usar o formato AAAA-MM."
                )
            date_to = date(
                date_from.year,
                date_from.month,
                calendar.monthrange(date_from.year, date_from.month)[1],
            )
            return date_from, date_to
        if raw_from in (None, "") and raw_to in (None, ""):
            date_from = today.replace(day=1)
            date_to = today.replace(
                day=calendar.monthrange(today.year, today.month)[1]
            )
        elif raw_from in (None, "") or raw_to in (None, ""):
            raise RepositoryValidationError(
                "Informe as datas inicial e final do período."
            )
        else:
            try:
                date_from = date.fromisoformat(raw_from)
                date_to = date.fromisoformat(raw_to)
            except (TypeError, ValueError) as error:
                raise RepositoryValidationError(
                    "O período deve usar datas válidas no formato AAAA-MM-DD."
                ) from error
            if date_from.isoformat() != raw_from or date_to.isoformat() != raw_to:
                raise RepositoryValidationError(
                    "O período deve usar datas válidas no formato AAAA-MM-DD."
                )
            if date_from > date_to:
                raise RepositoryValidationError(
                    "A data inicial não pode ser posterior à data final."
                )
        return date_from, date_to

    def get_dashboard(self, user_id, query):
        today = self._today(user_id)
        date_from, date_to = self._period(query, today)
        incomes, expenses = self.repository.period_activity(
            user_id,
            date_from.isoformat(),
            date_to.isoformat(),
            today.isoformat(),
        )

        monthly = {
            month: {
                "month": month,
                "received_income_cents": 0,
                "paid_expense_cents": 0,
                "result_cents": 0,
            }
            for month in _month_keys(date_from, date_to)
        }
        incomes_by_category = {}
        incomes_by_origin = {}
        account_activity = {}
        daily_activity = {}
        expense_types = {
            "fixed": {"type": "fixed", "label": "Fixas", "amount_cents": 0},
            "installments": {
                "type": "installments",
                "label": "Parcelas de cartão",
                "amount_cents": 0,
            },
            "variable": {
                "type": "variable",
                "label": "Variáveis",
                "amount_cents": 0,
            },
        }

        def account_totals(account_id):
            if account_id is None:
                return None
            return account_activity.setdefault(
                account_id,
                {
                    "received_income_cents": 0,
                    "pending_income_cents": 0,
                    "paid_expense_cents": 0,
                    "unpaid_expense_cents": 0,
                },
            )

        def day_totals(value):
            return daily_activity.setdefault(
                value,
                {"income_cents": 0, "expense_cents": 0},
            )

        received_income_cents = pending_income_cents = 0
        pending_income_count = 0
        for income in incomes:
            category = incomes_by_category.setdefault(
                income["category_id"],
                {
                    "category_id": income["category_id"],
                    "category_name": income["category_name"],
                    "amount_cents": 0,
                },
            )
            category["amount_cents"] += income["amount_cents"]
            origin = incomes_by_origin.setdefault(
                income["origin_id"],
                {
                    "origin_id": income["origin_id"],
                    "origin_name": income["origin_name"],
                    "amount_cents": 0,
                },
            )
            origin["amount_cents"] += income["amount_cents"]
            account = account_totals(income["account_id"])
            if income["status"] == "received":
                received_income_cents += income["amount_cents"]
                month = income["received_date"][:7]
                if month in monthly:
                    monthly[month]["received_income_cents"] += income["amount_cents"]
                day_totals(income["received_date"])["income_cents"] += (
                    income["amount_cents"]
                )
                if account is not None:
                    account["received_income_cents"] += income["amount_cents"]
            else:
                pending_income_cents += income["amount_cents"]
                pending_income_count += 1
                if account is not None:
                    account["pending_income_cents"] += income["amount_cents"]

        paid_expense_cents = pending_expense_cents = overdue_expense_cents = 0
        pending_expense_count = overdue_expense_count = 0
        expenses_by_category = {}
        for expense in expenses:
            account = account_totals(expense["account_id"])
            expense_type = (
                "installments"
                if expense["origin"] == "card"
                else "fixed"
                if expense["expense_type"] == "fixed"
                else "variable"
            )
            expense_types[expense_type]["amount_cents"] += expense["amount_cents"]
            category = expenses_by_category.setdefault(
                expense["category_id"],
                {
                    "category_id": expense["category_id"],
                    "category_name": expense["category_name"],
                    "amount_cents": 0,
                },
            )
            category["amount_cents"] += expense["amount_cents"]
            if expense["status"] == "paid":
                paid_expense_cents += expense["amount_cents"]
                month = expense["paid_date"][:7]
                if month in monthly:
                    monthly[month]["paid_expense_cents"] += expense["amount_cents"]
                day_totals(expense["paid_date"])["expense_cents"] += (
                    expense["amount_cents"]
                )
                if account is not None:
                    account["paid_expense_cents"] += expense["amount_cents"]
            elif expense["due_date"] < today.isoformat():
                overdue_expense_cents += expense["amount_cents"]
                overdue_expense_count += 1
                if account is not None:
                    account["unpaid_expense_cents"] += expense["amount_cents"]
            else:
                pending_expense_cents += expense["amount_cents"]
                pending_expense_count += 1
                if account is not None:
                    account["unpaid_expense_cents"] += expense["amount_cents"]

        total_expense_cents = (
            paid_expense_cents + pending_expense_cents + overdue_expense_cents
        )
        total_income_cents = received_income_cents + pending_income_cents
        for month in monthly.values():
            month["result_cents"] = (
                month["received_income_cents"] - month["paid_expense_cents"]
            )

        for category in expenses_by_category.values():
            category["share_basis_points"] = _percentage_basis_points(
                category["amount_cents"], total_expense_cents
            )
        for category in incomes_by_category.values():
            category["share_basis_points"] = _percentage_basis_points(
                category["amount_cents"], total_income_cents
            )
        category_ranking = sorted(
            expenses_by_category.values(),
            key=lambda item: (-item["amount_cents"], item["category_name"].casefold()),
        )
        income_category_ranking = sorted(
            incomes_by_category.values(),
            key=lambda item: (-item["amount_cents"], item["category_name"].casefold()),
        )
        income_origin_ranking = sorted(
            incomes_by_origin.values(),
            key=lambda item: (-item["amount_cents"], item["origin_name"].casefold()),
        )
        daily_chart = []
        running_cash_flow_cents = 0
        if date_from.year == date_to.year and date_from.month == date_to.month:
            chart_dates = (
                date_from + timedelta(days=offset)
                for offset in range((date_to - date_from).days + 1)
            )
        else:
            chart_dates = sorted(
                date.fromisoformat(value) for value in daily_activity
            )
        for chart_date in chart_dates:
            values = daily_activity.get(
                chart_date.isoformat(),
                {"income_cents": 0, "expense_cents": 0},
            )
            net_cents = values["income_cents"] - values["expense_cents"]
            running_cash_flow_cents += net_cents
            daily_chart.append(
                {
                    "date": chart_date.isoformat(),
                    "day": chart_date.day,
                    "income_cents": values["income_cents"],
                    "expense_cents": values["expense_cents"],
                    "net_cents": net_cents,
                    "cumulative_cents": running_cash_flow_cents,
                }
            )

        realized_result_cents = received_income_cents - paid_expense_cents
        projected_result_cents = (
            received_income_cents
            + pending_income_cents
            - paid_expense_cents
            - pending_expense_cents
            - overdue_expense_cents
        )
        configuration = self.configuration.get_configuration(
            user_id, balance_as_of=today.isoformat()
        )
        current_balance_cents = configuration["total_balance_cents"]

        opening_date = (
            date_from - timedelta(days=1)
            if date_from > date.min
            else date_from
        )
        opening_configuration = self.configuration.get_configuration(
            user_id, balance_as_of=opening_date.isoformat()
        )
        period_balance_date = min(date_to, today)
        period_configuration = (
            configuration
            if period_balance_date == today
            else self.configuration.get_configuration(
                user_id, balance_as_of=period_balance_date.isoformat()
            )
        )
        period_balance_cents = period_configuration["total_balance_cents"]
        projected_period_balance_cents = (
            period_balance_cents
            + pending_income_cents
            - pending_expense_cents
            - overdue_expense_cents
        )

        previous_period = _previous_month_period(date_from)
        previous_income_cents = previous_expense_cents = 0
        previous_invoice_cents = previous_balance_cents = 0
        previous_month = None
        if previous_period is not None:
            previous_start, previous_end = previous_period
            previous_month = previous_start.strftime("%Y-%m")
            previous_incomes, previous_expenses = self.repository.period_activity(
                user_id,
                previous_start.isoformat(),
                previous_end.isoformat(),
                today.isoformat(),
            )
            previous_income_cents = sum(
                item["amount_cents"]
                for item in previous_incomes
                if item["status"] == "received"
            )
            previous_expense_cents = sum(
                item["amount_cents"]
                for item in previous_expenses
                if item["status"] == "paid"
            )
            previous_invoice_cents = self.repository.invoice_total(
                user_id, previous_month
            )
            previous_balance_date = min(previous_end, today)
            previous_balance_cents = self.configuration.get_configuration(
                user_id, balance_as_of=previous_balance_date.isoformat()
            )["total_balance_cents"]

        current_month = date_from.strftime("%Y-%m")
        total_invoice_cents = self.repository.invoice_total(
            user_id, current_month
        )
        month_comparison = {
            "previous_month": previous_month,
            "received_income_change_basis_points": (
                _percentage_basis_points(
                    received_income_cents - previous_income_cents,
                    abs(previous_income_cents),
                )
                if previous_period is not None
                else None
            ),
            "paid_expense_change_basis_points": (
                _percentage_basis_points(
                    paid_expense_cents - previous_expense_cents,
                    abs(previous_expense_cents),
                )
                if previous_period is not None
                else None
            ),
            "invoice_total_change_basis_points": (
                _percentage_basis_points(
                    total_invoice_cents - previous_invoice_cents,
                    abs(previous_invoice_cents),
                )
                if previous_period is not None
                else None
            ),
            "balance_change_basis_points": (
                _percentage_basis_points(
                    period_balance_cents - previous_balance_cents,
                    abs(previous_balance_cents),
                )
                if previous_period is not None
                else None
            ),
        }

        opening_accounts = {
            account["id"]: account
            for account in opening_configuration["accounts"]
        }
        account_rows = []
        for account in period_configuration["accounts"]:
            activity = account_activity.get(account["id"], {})
            opening_account = opening_accounts.get(account["id"], {})
            projected_account_balance = (
                account["current_balance_cents"]
                + activity.get("pending_income_cents", 0)
                - activity.get("unpaid_expense_cents", 0)
            )
            account_rows.append(
                {
                    "id": account["id"],
                    "name": account["name"],
                    "kind": account["kind"],
                    "opening_balance_cents": opening_account.get(
                        "current_balance_cents", 0
                    ),
                    "received_income_cents": activity.get(
                        "received_income_cents", 0
                    ),
                    "paid_expense_cents": activity.get("paid_expense_cents", 0),
                    "current_balance_cents": account["current_balance_cents"],
                    "projected_balance_cents": projected_account_balance,
                }
            )

        realized_months = sum(
            month["received_income_cents"] > 0
            or month["paid_expense_cents"] > 0
            for month in monthly.values()
        )
        average_monthly_income_cents = _rounded_ratio(
            received_income_cents, realized_months
        )
        average_monthly_expense_cents = _rounded_ratio(
            paid_expense_cents, realized_months
        )

        investment_items = self.investments.list_investments(user_id)["items"]
        invested_principal_cents = sum(
            item["opening_balance_cents"]
            + item["deposits_cents"]
            - item["withdrawals_cents"]
            for item in investment_items
        )
        portfolio_balance_cents = sum(
            item["position_cents"] for item in investment_items
        )
        debt_items = self.debts.list_debts(user_id)
        active_debts = [debt for debt in debt_items if debt["status"] == "active"]
        total_debt_cents = sum(
            debt["original_amount_cents"] for debt in active_debts
        )
        total_debt_installments = sum(
            debt["installment_count"] for debt in active_debts
        )
        paid_debt_installments = 0
        debt_balance_cents = 0
        for debt in active_debts:
            paid_installments = min(
                debt["installment_count"],
                debt["opening_paid_installment_count"]
                + sum(item["status"] == "paid" for item in debt["installments"]),
            )
            remaining_installments = max(
                debt["installment_count"] - paid_installments, 0
            )
            paid_debt_installments += paid_installments
            debt_balance_cents += (
                remaining_installments * debt["installment_amount_cents"]
            )

        upcoming_items = []
        for item in self.repository.upcoming_items(user_id):
            due_date = date.fromisoformat(item["due_date"])
            upcoming_items.append(
                {
                    "id": item["id"],
                    "type": item["item_type"],
                    "description": item["description"],
                    "amount_cents": item["amount_cents"],
                    "due_date": item["due_date"],
                    "overdue": due_date < today,
                }
            )
        upcoming_items.sort(
            key=lambda item: (
                not item["overdue"],
                item["due_date"],
                item["type"],
                item["id"],
            )
        )

        return {
            "as_of_date": today.isoformat(),
            "period": {
                "from_date": date_from.isoformat(),
                "to_date": date_to.isoformat(),
                "label": (
                    f"{_format_date(date_from.isoformat())} a "
                    f"{_format_date(date_to.isoformat())}"
                ),
            },
            "summary": {
                "current_balance_cents": current_balance_cents,
                "opening_balance_cents": opening_configuration[
                    "total_balance_cents"
                ],
                "period_balance_cents": period_balance_cents,
                "projected_period_balance_cents": projected_period_balance_cents,
                "received_income_cents": received_income_cents,
                "pending_income_cents": pending_income_cents,
                "pending_income_count": pending_income_count,
                "paid_expense_cents": paid_expense_cents,
                "pending_expense_cents": pending_expense_cents,
                "pending_expense_count": pending_expense_count,
                "overdue_expense_cents": overdue_expense_cents,
                "overdue_expense_count": overdue_expense_count,
                "realized_result_cents": realized_result_cents,
                "projected_result_cents": projected_result_cents,
                "projected_balance_cents": (
                    current_balance_cents
                    + pending_income_cents
                    - pending_expense_cents
                    - overdue_expense_cents
                ),
                "total_expense_cents": total_expense_cents,
                "total_income_cents": total_income_cents,
                "total_invoice_cents": total_invoice_cents,
                "month_comparison": month_comparison,
                "average_monthly_income_cents": average_monthly_income_cents,
                "average_monthly_expense_cents": average_monthly_expense_cents,
                "savings_rate_basis_points": _percentage_basis_points(
                    realized_result_cents, received_income_cents
                ),
                "committed_rate_basis_points": _percentage_basis_points(
                    total_expense_cents, total_income_cents
                ),
                "invested_principal_cents": invested_principal_cents,
                "portfolio_balance_cents": portfolio_balance_cents,
                "total_debt_cents": total_debt_cents,
                "debt_balance_cents": debt_balance_cents,
                "remaining_debt_installment_count": (
                    total_debt_installments - paid_debt_installments
                ),
                "debt_installments_progress_basis_points": (
                    _percentage_basis_points(
                        paid_debt_installments, total_debt_installments
                    )
                    if total_debt_installments
                    else None
                ),
            },
            "charts": {
                "monthly": list(monthly.values()),
                "daily_activity": daily_chart,
                "incomes_by_category": income_category_ranking,
                "incomes_by_origin": income_origin_ranking,
                "expenses_by_category": category_ranking,
                "expenses_by_type": list(expense_types.values()),
            },
            "accounts": account_rows,
            "upcoming_items": upcoming_items,
            "goals": self.goals.list_goals(user_id, as_of=today)["items"],
        }
