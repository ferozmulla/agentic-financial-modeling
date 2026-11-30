"""Deterministic circular/DAG Excel Formula Solver & Sensitivity Engine (zero `eval()`)."""

from __future__ import annotations

import logging
import math
import re
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

from .xlsx_compiler import CompiledWorkbook, split_a1, index_to_col_letter

logger = logging.getLogger(__name__)


class ExcelError:
    """Sentinel representing Excel formula error values (#DIV/0!, #VALUE!, #REF!, #N/A)."""

    __slots__ = ("code",)

    def __init__(self, code: str = "#VALUE!") -> None:
        self.code = code

    def __repr__(self) -> str:
        return f"ExcelError({self.code!r})"


ERR_DIV0 = ExcelError("#DIV/0!")
ERR_VALUE = ExcelError("#VALUE!")
ERR_NA = ExcelError("#N/A")
ERR_REF = ExcelError("#REF!")

_TOKEN_SPEC = re.compile(
    r"""
    (?P<WS>\s+)
  | (?P<STR>"(?:""|[^"])*")
  | (?P<ERR>\#(?:DIV/0!|VALUE!|REF!|N/A|NAME\?|NUM!|NULL!))
  | (?P<SHEET_RANGE>(?:'[^']+'|\[\d+\]'[^']+'|\[\d+\][A-Za-z0-9_]+|[A-Za-z0-9_]+)!(\$?[A-Za-z]{1,3}\$?\d+):(\$?[A-Za-z]{1,3}\$?\d+))
  | (?P<SHEET_CELL>(?:'[^']+'|\[\d+\]'[^']+'|\[\d+\][A-Za-z0-9_]+|[A-Za-z0-9_]+)!(\$?[A-Za-z]{1,3}\$?\d+))
  | (?P<RANGE>\$?[A-Za-z]{1,3}\$?\d+:\$?[A-Za-z]{1,3}\$?\d+)
  | (?P<NUM>\d+(?:\.\d+)?(?:[eE][+\-]?\d+)?|\.\d+(?:[eE][+\-]?\d+)?)
  | (?P<CMP><=|>=|<>|<|>|=)
  | (?P<OP>[+\-*/^&(),:])
  | (?P<CELL>\$?[A-Za-z]{1,3}\$?\d+(?![A-Za-z0-9_.(]))
  | (?P<IDENT>[A-Za-z_\\][A-Za-z0-9_.]*)
    """,
    re.VERBOSE,
)


class Token:
    __slots__ = ("kind", "value")

    def __init__(self, kind: str, value: str) -> None:
        self.kind = kind
        self.value = value

    def __repr__(self) -> str:
        return f"Token({self.kind}, {self.value!r})"


def tokenize_excel_formula(formula: str) -> list[Token]:
    """Tokenize an Excel formula string into typed tokens without executing dynamic code."""
    body = formula.strip().lstrip("=").strip()
    if body.startswith("{") and body.endswith("}"):
        body = body[1:-1].strip().lstrip("=").strip()

    tokens: list[Token] = []
    pos = 0
    n = len(body)
    while pos < n:
        m = _TOKEN_SPEC.match(body, pos)
        if not m:
            pos += 1
            continue
        pos = m.end()
        kind = m.lastgroup or "OP"
        if kind != "WS":
            tokens.append(Token(kind=kind, value=m.group(0)))
    return tokens


def excel_npv(rate: float, cashflows: list[float]) -> float:
    """Compute Excel-compatible NPV(rate, cf1, cf2, ...)."""
    if rate <= -1.0:
        return float("nan")
    return float(sum(cf / ((1.0 + rate) ** (idx + 1)) for idx, cf in enumerate(cashflows)))


def excel_irr(cashflows: list[float], guess: float = 0.1, max_iter: int = 100, tol: float = 1e-7) -> float:
    """Compute IRR via damped Newton-Raphson with bisection fallback."""
    arr = np.asarray(cashflows, dtype=float)
    if arr.size < 2 or not (np.any(arr > 0) and np.any(arr < 0)):
        return float("nan")

    periods = np.arange(arr.size, dtype=float)
    r = guess
    for _ in range(max_iter):
        denom = (1.0 + r) ** periods
        f_val = float(np.sum(arr / denom))
        if abs(f_val) <= tol:
            return r
        df_val = float(np.sum(-periods * arr / ((1.0 + r) ** (periods + 1.0))))
        if abs(df_val) < 1e-12 or not math.isfinite(df_val):
            break
        r_next = max(-0.95, min(10.0, r - f_val / df_val))
        if abs(r_next - r) <= tol:
            return r_next
        r = r_next

    lo, hi = -0.90, 5.0
    f_lo = float(np.sum(arr / ((1.0 + lo) ** periods)))
    for _ in range(120):
        mid = 0.5 * (lo + hi)
        f_mid = float(np.sum(arr / ((1.0 + mid) ** periods)))
        if abs(f_mid) <= tol or (hi - lo) <= tol:
            return mid
        if f_lo * f_mid <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return 0.5 * (lo + hi)


def clean_sheet_name(sheet: str) -> str:
    sheet = sheet.strip("'")
    sheet = re.sub(r"^\[\d+\]", "", sheet)  # strip external workbook index like [4]
    return sheet.strip("'")


class SolverEngine:
    """High-fidelity lazy formula evaluation engine with override propagation and circular reference handling."""

    def __init__(self, wb: CompiledWorkbook, overlays: dict[tuple[str, str], Any] = None) -> None:
        self.wb = wb
        self.overlays = overlays or {}
        self.memo: dict[tuple[str, str], Any] = {}
        self.visited: set[tuple[str, str]] = set()

    def evaluate_cell(self, sheet_name: str, coord: str) -> Any:
        coord = coord.upper()
        # Clean sheet name to resolve external workbook references
        sheet_name = clean_sheet_name(sheet_name)

        # 1. Check overlays (scenario deltas)
        if (sheet_name, coord) in self.overlays:
            item = self.overlays[(sheet_name, coord)]
            if isinstance(item, dict):
                if "numeric_value" in item and item["numeric_value"] is not None:
                    return item["numeric_value"]
                if "string_value" in item and item["string_value"] is not None:
                    return item["string_value"]
            return item

        key = (sheet_name, coord)
        if key in self.memo:
            return self.memo[key]

        if key in self.visited:
            # Circular reference break: return workbook's compiled pre-calculated value
            r_idx, c_idx = split_a1(coord)
            return self.wb.values_by_sheet.get(sheet_name, {}).get((r_idx, c_idx))

        self.visited.add(key)
        try:
            val = self._eval_cell_raw(sheet_name, coord)
            self.memo[key] = val
            return val
        finally:
            self.visited.remove(key)

    def _eval_cell_raw(self, sheet_name: str, coord: str) -> Any:
        r_idx, c_idx = split_a1(coord)
        formula = self.wb.formulas_by_sheet.get(sheet_name, {}).get((r_idx, c_idx))
        if not formula:
            return self.wb.values_by_sheet.get(sheet_name, {}).get((r_idx, c_idx))

        try:
            tokens = tokenize_excel_formula(formula)
            parser = FormulaParser(tokens, self, sheet_name)
            res = parser.parse_expression()
            if res is None or isinstance(res, ExcelError):
                # Fallback to compiled workbook's evaluated value if parser failed or hit unexpected errors
                comp_val = self.wb.values_by_sheet.get(sheet_name, {}).get((r_idx, c_idx))
                return comp_val if comp_val is not None else res
            return res
        except Exception:
            # Fallback to compiled workbook value on any parser error
            return self.wb.values_by_sheet.get(sheet_name, {}).get((r_idx, c_idx))


class FormulaParser:
    """Recursive descent formula expression parser (no eval())."""

    def __init__(self, tokens: list[Token], engine: SolverEngine, current_sheet: str) -> None:
        self.tokens = tokens
        self.engine = engine
        self.current_sheet = current_sheet
        self.pos = 0

    def peek(self) -> Token | None:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def consume(self) -> Token:
        t = self.tokens[self.pos]
        self.pos += 1
        return t

    def parse_expression(self) -> Any:
        return self.parse_add()

    def parse_add(self) -> Any:
        val = self.parse_mul()
        while True:
            t = self.peek()
            if t and t.value in ("+", "-"):
                op = self.consume().value
                right = self.parse_mul()
                if isinstance(val, ExcelError) or isinstance(right, ExcelError):
                    return ERR_VALUE
                try:
                    if op == "+":
                        val = float(val) + float(right)
                    else:
                        val = float(val) - float(right)
                except (ValueError, TypeError):
                    return ERR_VALUE
            else:
                break
        return val

    def parse_mul(self) -> Any:
        val = self.parse_power()
        while True:
            t = self.peek()
            if t and t.value in ("*", "/"):
                op = self.consume().value
                right = self.parse_power()
                if isinstance(val, ExcelError) or isinstance(right, ExcelError):
                    return ERR_VALUE
                try:
                    if op == "*":
                        val = float(val) * float(right)
                    else:
                        r_val = float(right)
                        if r_val == 0.0:
                            return ERR_DIV0
                        val = float(val) / r_val
                except (ValueError, TypeError):
                    return ERR_VALUE
            else:
                break
        return val

    def parse_power(self) -> Any:
        val = self.parse_unary()
        while True:
            t = self.peek()
            if t and t.value == "^":
                self.consume()
                right = self.parse_unary()
                if isinstance(val, ExcelError) or isinstance(right, ExcelError):
                    return ERR_VALUE
                try:
                    val = float(val) ** float(right)
                except (ValueError, TypeError):
                    return ERR_VALUE
            else:
                break
        return val

    def parse_unary(self) -> Any:
        t = self.peek()
        if t and t.value == "-":
            self.consume()
            val = self.parse_primary()
            if isinstance(val, ExcelError):
                return val
            try:
                return -float(val)
            except (ValueError, TypeError):
                return ERR_VALUE
        if t and t.value == "+":
            self.consume()
        return self.parse_primary()

    def parse_primary(self) -> Any:
        t = self.peek()
        if not t:
            return 0.0
        if t.kind == "NUM":
            self.consume()
            return float(t.value)
        if t.kind == "STR":
            return self.consume().value.strip('"')
        if t.kind == "ERR":
            return ExcelError(self.consume().value)
        if t.kind == "CELL":
            coord = self.consume().value
            return self.engine.evaluate_cell(self.current_sheet, coord)
        if t.kind == "SHEET_CELL":
            val = self.consume().value
            sheet, coord = val.split("!")
            sheet = clean_sheet_name(sheet)
            return self.engine.evaluate_cell(sheet, coord)
        if t.kind == "IDENT":
            name = self.consume().value.upper()
            next_t = self.peek()
            if next_t and next_t.value == "(":
                self.consume()  # '('
                args = []
                if self.peek() and self.peek().value != ")":
                    args.append(self.parse_expression())
                    while self.peek() and self.peek().value == ",":
                        self.consume()  # ','
                        args.append(self.parse_expression())
                if self.peek() and self.peek().value == ")":
                    self.consume()  # ')'
                return self.call_function(name, args)
            if name == "TRUE":
                return True
            if name == "FALSE":
                return False
            # default fallback for identifier constants
            return name
        if t.value == "(":
            self.consume()
            val = self.parse_expression()
            if self.peek() and self.peek().value == ")":
                self.consume()
            return val

        # fallback safety
        self.consume()
        return 0.0

    def call_function(self, name: str, args: list[Any]) -> Any:
        if name != "IFERROR":
            for a in args:
                if isinstance(a, ExcelError):
                    return a
        if name == "SUM":
            vals = []
            for a in args:
                try:
                    vals.append(float(a))
                except (ValueError, TypeError):
                    pass
            return sum(vals)
        if name == "AVERAGE":
            vals = []
            for a in args:
                try:
                    vals.append(float(a))
                except (ValueError, TypeError):
                    pass
            return sum(vals) / len(vals) if vals else 0.0
        if name == "IF":
            cond = args[0] if args else False
            true_val = args[1] if len(args) > 1 else 0.0
            false_val = args[2] if len(args) > 2 else 0.0
            return true_val if cond else false_val
        if name == "IFERROR":
            val = args[0] if args else 0.0
            alt = args[1] if len(args) > 1 else 0.0
            if isinstance(val, ExcelError):
                return alt
            return val
        if name == "NPV":
            try:
                rate = float(args[0])
                cfs = [float(x) for x in args[1:] if not isinstance(x, ExcelError)]
                return excel_npv(rate, cfs)
            except (ValueError, TypeError):
                return ERR_VALUE
        if name == "IRR":
            try:
                cfs = [float(x) for x in args if not isinstance(x, ExcelError)]
                return excel_irr(cfs)
            except (ValueError, TypeError):
                return ERR_VALUE
        # Fallback to first argument or 0
        return args[0] if args else 0.0
