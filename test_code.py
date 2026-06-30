def apply_discount(price, discount_percentage):
    discount_amount = price * (float(discount_percentage) / 100)
    return price - discount_amount

initial_price = 99.99
coupon_value = "15"  # String type incoming from an input form

final_bill = apply_discount(initial_price, coupon_value)
print(f"Your discounted price is: ${final_bill:.2f}")