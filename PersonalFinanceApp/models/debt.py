
class Debt:
    def __init__(self, debt_type, initial_amount, paid_amount, interest_rate):
        self.debt_type = debt_type
        self.initial_amount = initial_amount
        self.paid_amount = paid_amount
        self.interest_rate = interest_rate

        self.validate()

    def validate(self):
        if self.debt_type not in ["phải trả", "phải thu"]:
            raise ValueError("Loại công nợ phải là phải trả hoặc phải thu!")

        amounts = [self.initial_amount, self.paid_amount, self.interest_rate]

        for value in amounts:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("Các giá trị phải là số!")

        if self.initial_amount < 0:
            raise ValueError("Số tiền ban đầu không được âm!")

        if self.paid_amount < 0:
            raise ValueError("Số tiền đã thanh toán không được âm!")

        if self.paid_amount > self.initial_amount:
            raise ValueError("Số tiền thanh toán không được vượt quá ban đầu!")

        if self.interest_rate < 0:
            raise ValueError("Lãi suất không được âm!")

    def remaining_amount(self):
        return self.initial_amount - self.paid_amount

    def display(self):
        print("Loại công nợ:", self.debt_type)
        print("Số tiền ban đầu:", self.initial_amount)
        print("Đã thanh toán:", self.paid_amount)
        print("Lãi suất:", self.interest_rate, "%")
        print("Còn lại:", self.remaining_amount())
