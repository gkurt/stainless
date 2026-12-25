# Cart totals

Checkout got slow last month, so we tried the total two ways.
The first is a method on the cart, in the Rails app:

    def total
      line_items.sum { |item| item.price * item.quantity }
    end

The second is a small Rust service that does the same sum:

    pub fn total(&self) -> Result<u64, CartError> {
        self.items.iter()
            .map(|item| item.price.checked_mul(item.quantity))
            .sum::<Option<u64>>()
            .ok_or(CartError::Overflow)
    }

It is faster, and it works. If you call it, note that `total` can
return `Err(CartError::Overflow)`, so avoid a bare `.unwrap()` and
handle it like any other failed request.

We kept the Ruby one. Rust is a fine language for this, and nobody
on the team wants to look at it.
