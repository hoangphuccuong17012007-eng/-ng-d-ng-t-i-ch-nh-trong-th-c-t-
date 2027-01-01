"""Model quản lý mục tiêu tiết kiệm."""

from datetime import date, datetime


class SavingsContribution:

    def __init__(self, amount, contribution_date=None, note=""):

        if (isinstance(amount, bool)
                or not isinstance(amount, int)
                or amount <= 0):
            raise ValueError(
                "Số tiền đóng góp phải là số nguyên dương."
            )

        self.amount = amount
        self.contribution_date = contribution_date or date.today()
        self.note = note


class SavingsGoal:

    def __init__(self, name, target_amount,
                 deadline, saved_amount=0):

        self.name = name
        self.target_amount = target_amount
        self.deadline = self._parse_deadline(deadline)
        self.saved_amount = saved_amount
        self.contributions = []

        self.validate_data()

    @staticmethod
    def _parse_deadline(value):

        if isinstance(value, datetime):
            return value.date()

        if isinstance(value, date):
            return value

        if isinstance(value, str):
            try:
                return date.fromisoformat(value)
            except ValueError:
                raise ValueError(
                    "Thời hạn phải có định dạng YYYY-MM-DD."
                )

        raise ValueError(
            "Thời hạn phải là date hoặc chuỗi YYYY-MM-DD."
        )

    def validate_data(self):

        # Kiểm tra tên mục tiêu
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Tên mục tiêu không được để trống.")

        # Kiểm tra số tiền cần đạt
        if (isinstance(self.target_amount, bool)
                or not isinstance(self.target_amount, int)
                or self.target_amount <= 0):
            raise ValueError(
                "Số tiền mục tiêu phải là số nguyên dương."
            )

        # Kiểm tra số tiền đã tiết kiệm
        if (isinstance(self.saved_amount, bool)
                or not isinstance(self.saved_amount, int)
                or self.saved_amount < 0):
            raise ValueError(
                "Số tiền đã tiết kiệm không hợp lệ."
            )

        if self.saved_amount > self.target_amount:
            raise ValueError(
                "Số tiền tiết kiệm không được vượt mục tiêu."
            )

        return True

    @property
    def remaining_amount(self):
        return self.target_amount - self.saved_amount

    @property
    def progress_percentage(self):
        return self.saved_amount / self.target_amount * 100

    def add_contribution(self, amount,
                         contribution_date=None, note=""):

        contribution = SavingsContribution(
            amount, contribution_date, note
        )

        if self.saved_amount + amount > self.target_amount:
            raise ValueError(
                "Khoản đóng góp vượt quá mục tiêu còn thiếu."
            )

        self.saved_amount += amount
        self.contributions.append(contribution)

        return self.remaining_amount

    def __str__(self):
        return (
            f"SavingsGoal(name={self.name}, "
            f"target={self.target_amount:,} VND, "
            f"saved={self.saved_amount:,} VND, "
            f"remaining={self.remaining_amount:,} VND, "
            f"progress={self.progress_percentage:.1f}%, "
            f"deadline={self.deadline})"
        )
