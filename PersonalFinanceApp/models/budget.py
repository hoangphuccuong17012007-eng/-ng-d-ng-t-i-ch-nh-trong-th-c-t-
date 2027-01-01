
"""Model ngân sách cá nhân."""

import re


class Budget:
    def __init__(self, category, month, limit_amount):
        self.category = category
        self.month = month
        self.limit_amount = limit_amount
        self.validate_data()

    @staticmethod
    def is_valid_month(month):
        """Kiểm tra định dạng tháng YYYY-MM."""
        if not isinstance(month, str):
            return False

        return bool(
            re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month)
        )

    def validate_data(self):
        # Kiểm tra danh mục
        if not isinstance(self.category, str) or not self.category.strip():
            raise ValueError("Danh mục không được để trống.")

        # Kiểm tra tháng
        if not self.is_valid_month(self.month):
            raise ValueError("Tháng phải có định dạng YYYY-MM.")

        # Kiểm tra số tiền ngân sách
        if (isinstance(self.limit_amount, bool)
                or not isinstance(self.limit_amount, int)
                or self.limit_amount <= 0):
            raise ValueError("Số tiền ngân sách phải là số nguyên dương.")

        return True

    def __str__(self):
        return (
            f"Budget(category={self.category}, "
            f"month={self.month}, "
            f"limit_amount={self.limit_amount:,} VND)"
        )
