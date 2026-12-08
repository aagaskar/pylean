-- The integration test appends these checks to the transpiled example.
-- The function declarations are compared at arbitrary named universe levels.
example : @pylean_swap.{u, v, w} = @Function.swap.{u, v, w} := rfl
example : @pylean_bijective.{u, v} = @Function.Bijective.{u, v} := rfl
example : @pylean_left_inverse_surjective.{u, v} = @Function.LeftInverse.surjective.{u, v} := rfl
example : pylean_int_is_square = (IsSquare : Int → Prop) := rfl
example : pylean_int_sub_sq = (sub_sq : ∀ a b : Int, (a - b)^2 = a^2 - 2*a*b + b^2) := rfl
