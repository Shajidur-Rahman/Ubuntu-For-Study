#!/usr/bin/env python3
"""
Procedural HSC Higher Mathematics Problem Generator (v2.0)
Generates pen-and-paper HSC Calculus, Algebra, Vector, Matrix, and Integral
challenges with guaranteed integer answers.
"""
import math
import random


def gen_derivative_value():
    """Evaluate f'(x0) for a cubic polynomial."""
    a = random.choice([1, 2, 3])
    b = random.randint(-5, 5)
    c = random.randint(-7, 7)
    d = random.randint(-9, 9)
    x0 = random.randint(1, 3)

    ans = 3 * a * (x0 ** 2) + 2 * b * x0 + c
    sb = "+" if b >= 0 else "-"
    sc = "+" if c >= 0 else "-"
    sd = "+" if d >= 0 else "-"
    prob = (
        "Topic: Differentiation (Derivative Evaluation)\n"
        f"  Given: f(x) = {a}x³ {sb} {abs(b)}x² {sc} {abs(c)}x {sd} {abs(d)}\n"
        f"  Find f'({x0})."
    )
    return prob, ans


def gen_tangent_slope():
    """Slope of tangent dy/dx for a quadratic curve."""
    a = random.randint(2, 5)
    b = random.randint(-7, 7)
    c = random.randint(-8, 8)
    x0 = random.randint(2, 5)

    slope = 2 * a * x0 + b
    sb = "+" if b >= 0 else "-"
    sc = "+" if c >= 0 else "-"
    prob = (
        "Topic: Differentiation (Slope of Tangent)\n"
        f"  Find the slope of the tangent (dy/dx) to:\n"
        f"  y = {a}x² {sb} {abs(b)}x {sc} {abs(c)}\n"
        f"  at x = {x0}."
    )
    return prob, slope


def gen_stationary_point():
    """Find x where dy/dx = 0."""
    a = random.randint(1, 4)
    target_x = random.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5])
    b = -2 * a * target_x
    c = random.randint(-9, 9)

    sb = "+" if b >= 0 else "-"
    sc = "+" if c >= 0 else "-"
    prob = (
        "Topic: Differentiation (Stationary Point)\n"
        f"  For y = {a}x² {sb} {abs(b)}x {sc} {abs(c)},\n"
        "  find the x-coordinate where dy/dx = 0."
    )
    return prob, target_x


def gen_second_derivative():
    """Evaluate f''(x0) for a cubic."""
    a = random.randint(1, 4)
    b = random.randint(-6, 6)
    c = random.randint(-8, 8)
    x0 = random.randint(1, 4)

    ans = 6 * a * x0 + 2 * b
    sb = "+" if b >= 0 else "-"
    sc = "+" if c >= 0 else "-"
    prob = (
        "Topic: Differentiation (Second Derivative)\n"
        f"  Given: y = {a}x³ {sb} {abs(b)}x² {sc} {abs(c)}x\n"
        f"  Calculate d²y/dx² at x = {x0}."
    )
    return prob, ans


def gen_definite_integral():
    """Evaluate ∫_0^u (3ax² + 2bx + c) dx -> guaranteed integer."""
    a = random.randint(1, 3)
    b = random.randint(-3, 4)
    c = random.randint(-5, 6)
    u = random.randint(2, 4)

    # Antiderivative F(x) = a*x^3 + b*x^2 + c*x, F(0) = 0
    ans = a * (u ** 3) + b * (u ** 2) + c * u
    sb = "+" if b >= 0 else "-"
    sc = "+" if c >= 0 else "-"
    prob = (
        "Topic: Integration (Definite Integral)\n"
        f"  Evaluate: ∫ (from 0 to {u}) ({3 * a}x² {sb} {abs(2 * b)}x {sc} {abs(c)}) dx"
    )
    return prob, ans


def gen_quadratic_roots():
    """Algebra: alpha^2 + beta^2."""
    p = random.randint(4, 9)
    q = random.randint(2, 7)
    ans = p ** 2 - 2 * q
    prob = (
        "Topic: Quadratic Equations (Sum of Squares of Roots)\n"
        f"  If α and β are roots of x² - {p}x + {q} = 0,\n"
        "  calculate (α² + β²)."
    )
    return prob, ans


def gen_vector_dot():
    """Vector Dot Product in 3D."""
    u = [random.randint(-4, 5) for _ in range(3)]
    v = [random.randint(-4, 5) for _ in range(3)]
    ans = sum(u[i] * v[i] for i in range(3))

    def fmt_vec(vec):
        s1 = "+" if vec[1] >= 0 else "-"
        s2 = "+" if vec[2] >= 0 else "-"
        return f"{vec[0]}i {s1} {abs(vec[1])}j {s2} {abs(vec[2])}k"

    prob = (
        "Topic: Vectors (Scalar Dot Product)\n"
        f"  u = {fmt_vec(u)}\n"
        f"  v = {fmt_vec(v)}\n"
        "  Calculate u • v."
    )
    return prob, ans


def gen_2x2_determinant():
    """2x2 Matrix determinant."""
    a = random.randint(-5, 6)
    b = random.randint(-5, 6)
    c = random.randint(-5, 6)
    d = random.randint(-5, 6)
    ans = a * d - b * c
    prob = (
        "Topic: Matrices (Determinant)\n"
        "  Calculate |A| for:\n"
        f"    | {a:2d}  {b:2d} |\n"
        f"    | {c:2d}  {d:2d} |"
    )
    return prob, ans


def gen_binomial_coeff():
    """Binomial expansion coefficient of x^r in (1 + k*x)^n."""
    n = random.randint(4, 7)
    r = random.randint(2, min(3, n - 1))
    k = random.choice([-2, 2, 3])
    ans = math.comb(n, r) * (k ** r)
    sign = "+" if k > 0 else "-"
    prob = (
        "Topic: Binomial Expansion\n"
        f"  Find the coefficient of x^{r} in the expansion of (1 {sign} {abs(k)}x)^{n}."
    )
    return prob, ans


def gen_logarithm_eval():
    """Evaluate log_b(b^m) + log_c(c^n)."""
    b = random.choice([2, 3, 5])
    m = random.randint(2, 5)
    c = random.choice([2, 3, 4, 10])
    n = random.randint(2, 4)
    sign = random.choice([1, -1])
    ans = m + sign * n
    op = "+" if sign == 1 else "-"
    prob = (
        "Topic: Logarithms\n"
        f"  Evaluate: log_{b}({b ** m}) {op} log_{c}({c ** n})"
    )
    return prob, ans


ALL_GENERATORS = [
    gen_derivative_value,
    gen_tangent_slope,
    gen_stationary_point,
    gen_second_derivative,
    gen_definite_integral,
    gen_quadratic_roots,
    gen_vector_dot,
    gen_2x2_determinant,
    gen_binomial_coeff,
    gen_logarithm_eval,
]


def get_hsc_problem():
    return random.choice(ALL_GENERATORS)()


if __name__ == "__main__":
    for gen in ALL_GENERATORS:
        p, a = gen()
        print(p)
        print("Answer:", a, "\n")
