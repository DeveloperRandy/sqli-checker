"""
checker.py - a small static checker for SQL injection risks in Python.

It reads Python files without running them, finds every execute() and
executemany() call, traces the query back to where it was built, and
labels each call RISKY or SAFE with a plain-English reason. For RISKY
calls it prints a fixed version that uses ? placeholders.

Usage:  python3 checker.py FILE [FILE ...]
"""


import ast
import re
import sys




# 1. Find where a variable was set ---------------------------------------

def last_assignment(nodes, name, before_line):
    """Return the value of the last `name = ...` before the given line."""
    found = None
    for node in nodes:
        if isinstance(node, ast.Assign) and node.lineno < before_line:
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == name:
                    found = node
    return found


# 2. How was the query built? --------------------------------------------

def split_query(node):
    """Break a query into pieces: ("text", "...") or ("var", "name").
    Returns (style, pieces). style is None if the query is plain text."""
    text = lambda n: isinstance(n, ast.Constant) and isinstance(n.value, str)



    if text(node):                                            # "SELECT ..."
        return None, [("text", node.value)]

    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):   # +
        pieces = []
        def flatten(n):
            if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
                flatten(n.left)
                flatten(n.right)
            else:
                pieces.append(("text", n.value) if text(n) else ("var", ast.unparse(n)))
        flatten(node)
        return "+", pieces

    if isinstance(node, ast.JoinedStr):                       # f"...{x}..."
        pieces = [("var", ast.unparse(v.value)) if isinstance(v, ast.FormattedValue)
                  else ("text", v.value) for v in node.values]
        return "an f-string", pieces

    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "format" and text(node.func.value)):   # .format()
        return ".format()", fill(node.func.value.value, r"\{\}", node.args)

    if (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod)
            and text(node.left)):                             # "..." % x
        values = node.right.elts if isinstance(node.right, ast.Tuple) else [node.right]
        return "%", fill(node.left.value, r"%[sdif]", values)



    return "unknown", []


def fill(template, slot, values):
    """Split "a {} b" (or "a %s b") into text pieces and variable pieces."""
    chunks = re.split(slot, template)
    pieces = []
    for i, chunk in enumerate(chunks):
        pieces.append(("text", chunk))
        if i < len(values) and i < len(chunks) - 1:
            pieces.append(("var", ast.unparse(values[i])))
    return pieces


# 3. Build the fixed line ------------------------------------------------

def make_fix(pieces):
    """Put ? where each variable was, and list the variables separately."""
    query = "".join("?" if kind == "var" else value for kind, value in pieces)
    query = query.replace("'?'", "?").replace('"', '\\"')
    names = [value for kind, value in pieces if kind == "var"]
    params = "(" + ", ".join(names) + ("," if len(names) == 1 else "") + ")"
    return '"' + query + '"', params


# 4. Check one execute() call ---------------------------------------------



def check_call(call, nodes):
    """Return (verdict, reason, fix_lines)."""
    query = call.args[0]
    func = ast.unparse(call.func)
    var = None

    if isinstance(query, ast.Name):                 # execute(sql): trace sql back
        var = query.id
        assign = last_assignment(nodes, var, call.lineno)
        if assign is None:
            return "UNKNOWN", f"could not find where '{var}' was built", []
        query = assign.value

    style, pieces = split_query(query)

    if style is None:
        if len(call.args) > 1:
            return "SAFE", "uses ? placeholders and passes the values separately", []
        return "SAFE", "the query is fixed text with no variables in it", []
    if style == "unknown":
        return "UNKNOWN", "the query is built in a way this checker does not understand", []

    reason = f"the query is built with {style}, so user input becomes part of the SQL"
    fixed_query, params = make_fix(pieces)
    if var:
        reason = f"'{var}' is built on line {assign.lineno}, where " + reason
        return "RISKY", reason, [f"{var} = {fixed_query}", f"{func}({var}, {params})"]
    return "RISKY", reason, [f"{func}({fixed_query}, {params})"]


# 5. Check a whole file ---------------------------------------------------

def check_file(path):
    source = open(path).read()
    tree = ast.parse(source)
    lines = source.splitlines()



    # Check the main program and each function separately, so a variable
    # named sql in one function is never mixed up with sql in another.
    functions = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    main_body = [s for s in tree.body if not isinstance(s, ast.FunctionDef)]
    scopes = [main_body] + [f.body for f in functions]

    results = []
    for body in scopes:
        nodes = [n for stmt in body for n in ast.walk(stmt)]
        for node in nodes:
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in ("execute", "executemany") and node.args):
                results.append((node.lineno, *check_call(node, nodes)))

    print(path)
    if not results:
        print("  no execute() calls found")
    for lineno, verdict, reason, fix in sorted(results):
        print(f"  line {lineno}: {verdict}   {lines[lineno - 1].strip()}")
        print(f"    why: {reason}")
        for i, fix_line in enumerate(fix):
            print(f"    {'fix:' if i == 0 else '    '} {fix_line}")
    print()
    return [verdict for _, verdict, _, _ in results]



verdicts = []
for path in sys.argv[1:]:
    verdicts += check_file(path)
    
print(f"Summary: {verdicts.count('RISKY')} risky, {verdicts.count('SAFE')} safe, "
      f"{verdicts.count('UNKNOWN')} unknown in {len(sys.argv) - 1} file(s)")
