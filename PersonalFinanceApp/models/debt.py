"""Model quản lý khoản nợ."""


class Debt:

    # borrow: Nợ phải trả
    # lend: Nợ phải thu
    VALID_DIRECTIONS = ("borrow", "lend")

    def __init__(self, direction, initial_amount,
                 paid_amount=0, interest_rate=0):

        self.direction = direction
        self.initial_amount = initial_amount
        self.paid_amount = paid_amount
        self.interest_rate = interest_rate

        self.validate_data()

    def validate_data(self):

        # Kiểm tra loại nợ
        if self.direction not in self.VALID_DIRECTIONS:
            raise ValueError(
                "Loại nợ phải là borrow hoặc lend."
            )

        # Kiểm tra số tiền ban đầu
        if (isinstance(self.initial_amount, bool)
                or not isinstance(self.initial_amount, int)
                or self.initial_amount <= 0):
            raise ValueError(
                "Số tiền ban đầu phải là số nguyên dương."
            )

        # Kiểm tra số tiền đã thanh toán
        if (isinstance(self.paid_amount, bool)
                or not isinstance(self.paid_amount, int)
                or self.paid_amount < 0):
            raise ValueError(
                "Số tiền thanh toán không hợp lệ."
            )

        # Thanh toán không được vượt số tiền ban đầu
        if self.paid_amount > self.initial_amount:
            raise ValueError(
                "Số tiền đã thanh toán không được vượt quá số tiền ban đầu."
            )

        # Kiểm tra lãi suất
        if (isinstance(self.interest_rate, bool)
                or not isinstance(self.interest_rate, (int, float))
                or self.interest_rate < 0):
            raise ValueError("Lãi suất không hợp lệ.")

        return True

    @property
    def remaining_amount(self):
        return self.initial_amount - self.paid_amount

    @property
    def debt_type(self):
        if self.direction == "borrow":
            return "Phải trả"
        return "Phải thu"

    def __str__(self):
        return (
            f"Debt(type={self.debt_type}, "
            f"initial_amount={self.initial_amount:,} VND, "
            f"paid_amount={self.paid_amount:,} VND, "
            f"remaining_amount={self.remaining_amount:,} VND, "
            f"interest_rate={self.interest_rate}%)"
        )
