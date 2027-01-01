
import re


class Budget:
    def __init__(self, category, month, amount):
        self.category = category
        self.month = month
        self.amount = amount

        self.validate()

    def validate(self):
        if not isinstance(self.category, str) or not self.category.strip():
            raise ValueError("Danh mục không được để trống!")

        if not isinstance(self.month, str):
            raise ValueError("Tháng phải có dạng YYYY-MM!")

        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", self.month):
            raise ValueError("Tháng không hợp lệ! Ví dụ: 2027-01")

        if isinstance(self.amount, bool) or not isinstance(self.amount, (int, float)):
            raise ValueError("Số tiền phải là số!")

        if self.amount < 0:
            raise ValueError("Ngân sách không được âm!")

    def display(self):
        print("Danh mục:", self.category)
        print("Tháng:", self.month)
        print("Ngân sách:", self.amount)
