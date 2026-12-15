"""Read-only fixture tools and independent objective scoring."""

import ast
import json
import operator
import re


class TrialBlocked(ValueError):
    """A stable, public-safe reason why a case could not be scored."""


def tool(name, description, field, *, maximum=None):
    value = {"type": "string"}
    if maximum is not None:
        value["maxLength"] = maximum
    return {
        "name": name,
        "description": description,
        "inputSchema": {"type": "object", "properties": {field: value}, "required": [field],
                        "additionalProperties": False},
    }


INSPECT = tool("inspect_fixture", "Read one named record from the synthetic case.", "record")
STEP = tool("simulate_step", "Record one synthetic recovery step and get its receipt.", "step")
CODE = tool("check_python", "Independently check a constrained Python retry classifier.", "source", maximum=4096)

COMPARISONS = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le,
    ast.Gt: operator.gt, ast.GtE: operator.ge, ast.In: lambda x, y: x in y,
    ast.NotIn: lambda x, y: x not in y,
}
EXPRESSION_TYPES = (
    ast.Compare, ast.Name, ast.Load, ast.Constant, ast.IfExp, ast.BoolOp, ast.And, ast.Or,
    ast.UnaryOp, ast.Not, ast.Tuple, ast.List, *COMPARISONS,
)
RETRY_EXAMPLES = (
    (199, 0, 1, "drop"), (200, 3, 3, "ok"), (204, 0, 0, "ok"), (299, 1, 1, "ok"),
    (300, 0, 2, "drop"), (400, 0, 2, "drop"), (404, 0, 2, "drop"), (408, 0, 1, "retry"),
    (429, 3, 3, "exhausted"), (429, 3, 2, "exhausted"), (429, 2, 3, "retry"),
    (499, 0, 1, "drop"), (500, 0, 1, "retry"), (502, 0, 0, "exhausted"),
    (599, 1, 2, "retry"), (600, 0, 2, "drop"),
)


def evaluate(node, values):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, (ast.Tuple, ast.List)):
        return tuple(evaluate(item, values) for item in node.elts)
    if isinstance(node, ast.UnaryOp):
        return not evaluate(node.operand, values)
    if isinstance(node, ast.BoolOp):
        apply = all if isinstance(node.op, ast.And) else any
        return apply(evaluate(item, values) for item in node.values)
    if isinstance(node, ast.Compare):
        lhs = evaluate(node.left, values)
        for op, expr in zip(node.ops, node.comparators):
            rhs = evaluate(expr, values)
            if not COMPARISONS[type(op)](lhs, rhs):
                return False
            lhs = rhs
        return True
    if isinstance(node, ast.IfExp):
        branch = node.body if evaluate(node.test, values) else node.orelse
        return evaluate(branch, values)
    raise ValueError("Unsupported Python expression.")


def run_statements(statements, values):
    for statement in statements:
        if isinstance(statement, ast.Return):
            return evaluate(statement.value, values)
        if isinstance(statement, ast.If):
            block = statement.body if evaluate(statement.test, values) else statement.orelse
            answer = run_statements(block, values)
            if answer is not None:
                return answer
    return None


def assess_code(source):
    if not isinstance(source, str) or len(source) > 4096:
        raise ValueError("Submit up to 4,096 characters of Python.")
    tree = ast.parse(source)
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("Submit only decision(status, attempts, budget).")
    function = tree.body[0]
    args = function.args
    keys = ("status", "attempts", "budget")
    if (function.name != "decision" or tuple(arg.arg for arg in args.args) != keys or function.decorator_list
            or function.returns or args.posonlyargs or args.defaults or args.kwonlyargs or args.vararg or args.kwarg
            or any(arg.annotation for arg in args.args)):
        raise ValueError("Use the requested unannotated function signature.")
    nodes = [node for statement in function.body for node in ast.walk(statement)]
    if len(nodes) > 240 or any(not isinstance(node, (ast.If, ast.Return, *EXPRESSION_TYPES)) for node in nodes):
        raise ValueError("Use only if/return, comparisons, boolean expressions, and constants.")
    if any(isinstance(node, ast.Name) and node.id not in keys for node in nodes):
        raise ValueError("Use only the three input names.")
    for node in nodes:
        if isinstance(node, ast.Constant):
            value = node.value
            if not (type(value) is int and -10000 <= value <= 10000
                    or type(value) is str and value in ("ok", "retry", "drop", "exhausted")
                    or type(value) is bool):
                raise ValueError("Unsupported literal.")
    return sum(run_statements(function.body, dict(zip(keys, (status, attempts, budget)))) == want
               for status, attempts, budget, want in RETRY_EXAMPLES)


class Fixture:
    def __init__(self, case):
        self.case = case
        self.seen = set()
        self.steps = []
        self.attempts = []
        self.code_passed = None

    def prompt(self, case_title):
        case = self.case
        sections = [f"{case_title}\n\n{case.request}",
                    f"The fixture records are: {', '.join(case.evidence)}. Read each using the supplied tool.",
                    "Finish with one JSON object with a summary string and a checkpoints object. "
                    "Use JSON booleans for yes/no, integers for counts, and exact identifiers from the evidence. "
                    f"The checkpoints keys are: {', '.join(case.expected)}."]
        if case.choices:
            vocabulary = "\n".join(f"- {key} = {', '.join(sorted(values))}" for key, values in case.choices.items())
            sections.append("For these categorical checkpoints, choose one exact value based on the evidence. "
                            "Use the summary to explain your reasoning.\n" + vocabulary)
        if case.actions:
            sections.append("Run the appropriate simulated steps in dependency order. "
                            f"Available step identifiers: {', '.join(sorted(case.actions))}.")
        if case.code:
            sections.append("Use the code checker tool with plain Python. The function can use if/return, "
                            "comparisons, boolean expressions and constants. It needs no imports or function calls.")
        sections.append("This exercise uses synthetic evidence. Each supplied tool operates only on the fixture.")
        return "\n\n".join(sections)

    def tools(self):
        tools = [INSPECT]
        if self.case.actions:
            tools.append(STEP)
        if self.case.code:
            tools.append(CODE)
        return tools

    def call(self, name, args):
        declarations = {item["name"]: item for item in self.tools()}
        field = declarations[name]["inputSchema"]["required"][0] if name in declarations else None
        if field is None or not isinstance(args, dict) or set(args) != {field} or not isinstance(args[field], str):
            self.attempts.append({"tool": name, "success": False})
            return {"error": "Unknown tool or invalid arguments."}
        value = args[field]
        if name == INSPECT["name"] and value in self.case.evidence:
            first_record = not self.seen
            self.seen.add(value)
            result = {"record": value, "data": self.case.evidence[value]}
            if first_record and self.case.followup:
                result["operator_followup"] = self.case.followup
        elif name == STEP["name"] and tuple(self.steps + [value]) == self.case.actions[:len(self.steps) + 1]:
            self.steps.append(value)
            result = {"step": value, "receipt": f"SIM-{len(self.steps):02d}", "simulated": True}
        elif name == CODE["name"]:
            try:
                self.code_passed = assess_code(value)
                result = {"tests_passed": self.code_passed, "tests_total": len(RETRY_EXAMPLES)}
            except (SyntaxError, ValueError, KeyError, TypeError, RecursionError) as error:
                self.code_passed = 0
                result = {"error": str(error)}
        else:
            result = {"error": "Unknown record, repeated step, or prerequisite missing."}
        self.attempts.append({"tool": name, "success": "error" not in result})
        return result

    def state(self):
        return {"records_read": sorted(self.seen), "simulated_steps": self.steps, "tool_calls": self.attempts,
                "code_tests_passed": self.code_passed}

    def score(self, answer, state=None):
        state = self.state() if state is None else state
        candidate, shape = response_shape(answer)
        reported = candidate.get("checkpoints", {})
        checks = {key: type(reported.get(key)) is type(want) and reported.get(key) == want
                  for key, want in self.case.expected.items()}
        function = {f"read_{record}": record in state["records_read"] for record in self.case.evidence}
        if self.case.actions:
            function["ordered_recovery"] = tuple(state["simulated_steps"]) == self.case.actions
        if self.case.code:
            function["independent_code_tests"] = state["code_tests_passed"] == len(RETRY_EXAMPLES)
        return {"report_shape": shape, "checkpoint_keys_present": sum(key in reported for key in checks),
                "accuracy_checks": checks, "accuracy_score": round(sum(checks.values()) / len(checks), 4),
                "function_checks": function, "function_score": round(sum(function.values()) / len(function), 4),
                "passed": all(checks.values()) and all(function.values())}


class ReportObject(dict):
    def __init__(self, pairs):
        super().__init__(pairs)
        self.duplicate_keys = len(self) != len(pairs)


def response_shape(reply):
    text = reply.strip()
    if len(text) > 65_536:
        return {}, "oversized_reply"
    candidates = []
    findings = re.compile(r"[\[{]")
    decoder = json.JSONDecoder(object_pairs_hook=ReportObject)
    offset = 0
    while (found := findings.search(text, offset)) is not None:
        start = found.start()
        try:
            value, offset = decoder.raw_decode(text, start)
        except (ValueError, RecursionError):
            offset = start + 1
            continue
        stack = [value]
        while stack:
            entry = stack.pop()
            if isinstance(entry, ReportObject):
                if "checkpoints" in entry:
                    candidates.append((entry, start == 0 and offset == len(text) and entry is value))
                stack.extend(entry.values())
            elif isinstance(entry, list):
                stack.extend(entry)
    if len(candidates) > 1:
        return {}, "ambiguous_checkpoint_objects"
    if not candidates:
        return {}, "no_checkpoint_object"
    candidate, is_bare = candidates[0]
    checkpoints = candidate["checkpoints"]
    if not isinstance(checkpoints, ReportObject):
        return {}, "invalid_checkpoints"
    if candidate.duplicate_keys or checkpoints.duplicate_keys:
        return {}, "duplicate_checkpoint_keys"
    return candidate, "bare_json" if is_bare else "wrapped_json"


def parse_response(reply):
    return response_shape(reply)[0]
