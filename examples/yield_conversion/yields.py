"""A small analysis function with a unit error: acres are used as if they were hectares."""


def tonnes_per_hectare(kilograms, acres):
    if acres <= 0:
        raise ValueError("area must be positive")
    return kilograms / 1000 / acres
