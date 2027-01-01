
from datetime import date


class SavingsContribution:
    def __init__(self, amount, contribution_date):
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            raise ValueError("Số tiền đóng góp phải là số!")

        if amount <= 0:
            raise ValueError("Số tiền đóng góp phải lớn hơn 0!")

        try:
            date.fromisoformat(contribution_date)
        except (ValueError, TypeError):
            raise ValueError("Ngày phải có dạng YYYY-MM-DD!")

        self.amount = amount
        self.contribution_date = contribution_date


class SavingsGoal:
    def __init__(self, name, target_amount, deadline):
        self.name = name
        self.target_amount = target_amount
        self.deadline = deadline
        self.saved_amount = 0
        self.contributions = []

        self.validate()

    def validate(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Tên mục tiêu không được để trống!")

        if isinstance(self.target_amount, bool) or not isinstance(self.target_amount, (int, float)):
            raise ValueError("Số tiền mục tiêu phải là số!")

        if self.target_amount <= 0:
            raise ValueError("Số tiền mục tiêu phải lớn hơn 0!")

        try:
            date.fromisoformat(self.deadline)
        except (ValueError, TypeError):
            raise ValueError("Thời hạn phải có dạng YYYY-MM-DD!")

    def add_contribution(self, amount, contribution_date):
        contribution = SavingsContribution(amount, contribution_date)
        self.contributions.append(contribution)
        self.saved_amount += amount

    def remaining_amount(self):
        return max(0, self.target_amount - self.saved_amount)

    def completion_rate(self):
        return min(100, self.saved_amount / self.target_amount * 100)

    def display(self):
        print("Tên mục tiêu:", self.name)
        print("Số tiền cần đạt:", self.target_amount)
        print("Số tiền đã tiết kiệm:", self.saved_amount)
        print("Thời hạn:", self.deadline)
        print("Số tiền còn thiếu:", self.remaining_amount())
        print("Tỷ lệ hoàn thành:", round(self.completion_rate(), 2), "%")
