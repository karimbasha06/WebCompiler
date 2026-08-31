from flask import Flask, render_template, request
import subprocess
import os
import re

app = Flask(__name__)

# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PARSER = os.path.join(BASE_DIR, "output", "parser")


# ============================================================
# LEXICAL ANALYSIS
# ============================================================

def lexical_analysis(code):

    tokens = []

    keywords = {
        "int",
        "float",
        "char",
        "if",
        "else",
        "while",
        "return"
    }

    token_pattern = re.compile(
        r"""
        (?P<NUMBER>\d+(?:\.\d+)?)
        |(?P<IDENTIFIER>[A-Za-z_][A-Za-z0-9_]*)

        |(?P<GE>>=)
        |(?P<LE><=)
        |(?P<EQ>==)
        |(?P<NE>!=)
        |(?P<GT>>)
        |(?P<LT><)

        |(?P<ASSIGN>=)
        |(?P<PLUS>\+)
        |(?P<MINUS>-)
        |(?P<MULTIPLY>\*)
        |(?P<DIVIDE>/)

        |(?P<LPAREN>\()
        |(?P<RPAREN>\))

        |(?P<LBRACE>\{)
        |(?P<RBRACE>\})

        |(?P<SEMICOLON>;)

        |(?P<SKIP>[ \t\r\n]+)
        |(?P<COMMENT>//[^\n]*)
        |(?P<UNKNOWN>.)
        """,
        re.VERBOSE
    )

    for match in token_pattern.finditer(code):

        token_type = match.lastgroup
        lexeme = match.group()

        if token_type in ("SKIP", "COMMENT"):
            continue

        if token_type == "UNKNOWN":
            continue

        if token_type == "IDENTIFIER" and lexeme in keywords:
            token_type = "KEYWORD"

        tokens.append({
            "type": token_type,
            "lexeme": lexeme
        })

    return tokens


# ============================================================
# SYMBOL TABLE
# ============================================================

def generate_symbol_table(code):

    symbol_table = []

    lines = code.splitlines()

    for line in lines:

        line = line.strip()

        line = re.sub(r"//.*", "", line).strip()

        if not line:
            continue

        match = re.match(
            r"^(int|float|char)\s+"
            r"([A-Za-z_][A-Za-z0-9_]*)",
            line
        )

        if match:

            data_type = match.group(1)
            variable = match.group(2)

            exists = False

            for symbol in symbol_table:

                if symbol["name"] == variable:
                    exists = True
                    break

            if not exists:

                symbol_table.append({
                    "name": variable,
                    "type": data_type
                })

    return symbol_table


# ============================================================
# SEMANTIC ANALYSIS
# ============================================================

def semantic_analysis(code):

    declared = {}
    errors = []

    keywords = {
        "int",
        "float",
        "char",
        "if",
        "else",
        "while",
        "return"
    }

    lines = code.splitlines()

    for line_number, line in enumerate(lines, start=1):

        line = line.strip()

        if not line:
            continue

        line = re.sub(r"//.*", "", line).strip()

        if not line:
            continue

        # ----------------------------------------------------
        # DECLARATION
        # ----------------------------------------------------

        declaration = re.match(
            r"^(int|float|char)\s+"
            r"([A-Za-z_][A-Za-z0-9_]*)"
            r"\s*(?:=\s*(.*?))?;$",
            line
        )

        if declaration:

            data_type = declaration.group(1)
            variable = declaration.group(2)
            value = declaration.group(3)

            if variable in declared:

                errors.append(
                    f"Line {line_number}: "
                    f"Variable '{variable}' is already declared."
                )

            else:

                declared[variable] = data_type

            if value:

                identifiers = re.findall(
                    r"\b[A-Za-z_][A-Za-z0-9_]*\b",
                    value
                )

                for identifier in identifiers:

                    if (
                        identifier not in declared
                        and identifier not in keywords
                    ):

                        errors.append(
                            f"Line {line_number}: "
                            f"Variable '{identifier}' "
                            f"is not declared."
                        )

            continue

        # ----------------------------------------------------
        # IF / WHILE
        # ----------------------------------------------------

        if (
            line.startswith("if")
            or line.startswith("while")
        ):

            condition_match = re.search(
                r"\((.*?)\)",
                line
            )

            if condition_match:

                condition = condition_match.group(1)

                identifiers = re.findall(
                    r"\b[A-Za-z_][A-Za-z0-9_]*\b",
                    condition
                )

                for identifier in identifiers:

                    if (
                        identifier not in declared
                        and identifier not in keywords
                    ):

                        errors.append(
                            f"Line {line_number}: "
                            f"Variable '{identifier}' "
                            f"is not declared."
                        )

            continue

        # ----------------------------------------------------
        # ELSE
        # ----------------------------------------------------

        if line.startswith("else"):
            continue

        # ----------------------------------------------------
        # RETURN
        # ----------------------------------------------------

        if line.startswith("return"):

            match = re.match(
                r"^return\s*(.*);$",
                line
            )

            if match:

                value = match.group(1).strip()

                identifiers = re.findall(
                    r"\b[A-Za-z_][A-Za-z0-9_]*\b",
                    value
                )

                for identifier in identifiers:

                    if (
                        identifier not in declared
                        and identifier not in keywords
                    ):

                        errors.append(
                            f"Line {line_number}: "
                            f"Variable '{identifier}' "
                            f"is not declared."
                        )

            continue

        # ----------------------------------------------------
        # ASSIGNMENT
        # ----------------------------------------------------

        assignment = re.match(
            r"^([A-Za-z_][A-Za-z0-9_]*)"
            r"\s*=\s*(.*);$",
            line
        )

        if assignment:

            left = assignment.group(1)
            expression = assignment.group(2)

            if left not in declared:

                errors.append(
                    f"Line {line_number}: "
                    f"Variable '{left}' "
                    f"is not declared."
                )

            identifiers = re.findall(
                r"\b[A-Za-z_][A-Za-z0-9_]*\b",
                expression
            )

            for identifier in identifiers:

                if (
                    identifier not in declared
                    and identifier not in keywords
                ):

                    errors.append(
                        f"Line {line_number}: "
                        f"Variable '{identifier}' "
                        f"is not declared."
                    )

            continue

    if errors:

        return "\n".join(
            list(dict.fromkeys(errors))
        )

    return "✓ No semantic errors"


# ============================================================
# EXPRESSION TO TAC
# ============================================================

def expression_to_tac(
    expression,
    tac_lines,
    temp_counter
):

    expression = expression.strip()

    expression = re.sub(
        r"\s+",
        " ",
        expression
    )

    # --------------------------------------------------------
    # MULTIPLICATION / DIVISION
    # --------------------------------------------------------

    while True:

        match = re.search(
            r"([A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?)"
            r"\s*([*/])\s*"
            r"([A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?)",
            expression
        )

        if not match:
            break

        left = match.group(1)
        operator = match.group(2)
        right = match.group(3)

        temp_name = f"t{temp_counter[0]}"

        tac_lines.append(
            f"{temp_name} = "
            f"{left} {operator} {right}"
        )

        expression = (
            expression[:match.start()]
            + temp_name
            + expression[match.end():]
        )

        temp_counter[0] += 1

    # --------------------------------------------------------
    # ADDITION / SUBTRACTION
    # --------------------------------------------------------

    while True:

        match = re.search(
            r"([A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?)"
            r"\s*([+-])\s*"
            r"([A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?)",
            expression
        )

        if not match:
            break

        left = match.group(1)
        operator = match.group(2)
        right = match.group(3)

        temp_name = f"t{temp_counter[0]}"

        tac_lines.append(
            f"{temp_name} = "
            f"{left} {operator} {right}"
        )

        expression = (
            expression[:match.start()]
            + temp_name
            + expression[match.end():]
        )

        temp_counter[0] += 1

    return expression.strip()


# ============================================================
# THREE ADDRESS CODE
# ============================================================

def generate_tac(code):

    tac_lines = []

    temp_counter = [1]
    label_counter = [1]

    lines = [
        line.strip()
        for line in code.splitlines()
        if line.strip()
    ]

    i = 0

    while i < len(lines):

        line = re.sub(
            r"//.*",
            "",
            lines[i]
        ).strip()

        if not line:
            i += 1
            continue

        if line in ("{", "}"):
            i += 1
            continue

        # ====================================================
        # DECLARATION
        # ====================================================

        declaration = re.match(
            r"^(int|float|char)\s+"
            r"([A-Za-z_][A-Za-z0-9_]*)"
            r"\s*(?:=\s*(.*?))?;$",
            line
        )

        if declaration:

            variable = declaration.group(2)
            expression = declaration.group(3)

            if expression:

                result = expression_to_tac(
                    expression,
                    tac_lines,
                    temp_counter
                )

                tac_lines.append(
                    f"{variable} = {result}"
                )

            i += 1
            continue

        # ====================================================
        # IF STATEMENT
        # ====================================================

        if line.startswith("if"):

            condition_match = re.search(
                r"\((.*?)\)",
                line
            )

            if condition_match:

                condition = condition_match.group(1).strip()

                operator = None

                for op in [
                    ">=",
                    "<=",
                    "==",
                    "!=",
                    ">",
                    "<"
                ]:

                    if op in condition:
                        operator = op
                        break

                if operator:

                    left, right = condition.split(
                        operator,
                        1
                    )

                    left = left.strip()
                    right = right.strip()

                    true_label = f"L{label_counter[0]}"
                    false_label = f"L{label_counter[0] + 1}"
                    end_label = f"L{label_counter[0] + 2}"

                    label_counter[0] += 3

                    tac_lines.append(
                        f"if {left} {operator} {right} "
                        f"goto {true_label}"
                    )

                    tac_lines.append(
                        f"goto {false_label}"
                    )

                    tac_lines.append(
                        f"{true_label}:"
                    )

                    i += 1

                    if (
                        i < len(lines)
                        and lines[i] == "{"
                    ):
                        i += 1

                    # IF BLOCK

                    while (
                        i < len(lines)
                        and lines[i] != "}"
                    ):

                        current = lines[i]

                        assignment = re.match(
                            r"^([A-Za-z_][A-Za-z0-9_]*)"
                            r"\s*=\s*(.*);$",
                            current
                        )

                        if assignment:

                            variable = assignment.group(1)
                            expression = assignment.group(2)

                            result = expression_to_tac(
                                expression,
                                tac_lines,
                                temp_counter
                            )

                            tac_lines.append(
                                f"{variable} = {result}"
                            )

                        i += 1

                    # ELSE BLOCK

                    if (
                        i + 1 < len(lines)
                        and lines[i + 1].startswith("else")
                    ):

                        tac_lines.append(
                            f"goto {end_label}"
                        )

                        tac_lines.append(
                            f"{false_label}:"
                        )

                        i += 2

                        if (
                            i < len(lines)
                            and lines[i] == "{"
                        ):
                            i += 1

                        while (
                            i < len(lines)
                            and lines[i] != "}"
                        ):

                            current = lines[i]

                            assignment = re.match(
                                r"^([A-Za-z_][A-Za-z0-9_]*)"
                                r"\s*=\s*(.*);$",
                                current
                            )

                            if assignment:

                                variable = assignment.group(1)
                                expression = assignment.group(2)

                                result = expression_to_tac(
                                    expression,
                                    tac_lines,
                                    temp_counter
                                )

                                tac_lines.append(
                                    f"{variable} = {result}"
                                )

                            i += 1

                        tac_lines.append(
                            f"{end_label}:"
                        )

                    else:

                        tac_lines.append(
                            f"{false_label}:"
                        )

                    i += 1
                    continue

        # ====================================================
        # WHILE
        # ====================================================

        if line.startswith("while"):

            condition_match = re.search(
                r"\((.*?)\)",
                line
            )

            if condition_match:

                condition = condition_match.group(1).strip()

                operator = None

                for op in [
                    ">=",
                    "<=",
                    "==",
                    "!=",
                    ">",
                    "<"
                ]:

                    if op in condition:
                        operator = op
                        break

                if operator:

                    left, right = condition.split(
                        operator,
                        1
                    )

                    left = left.strip()
                    right = right.strip()

                    start_label = f"L{label_counter[0]}"
                    body_label = f"L{label_counter[0] + 1}"
                    end_label = f"L{label_counter[0] + 2}"

                    label_counter[0] += 3

                    tac_lines.append(
                        f"{start_label}:"
                    )

                    tac_lines.append(
                        f"if {left} {operator} {right} "
                        f"goto {body_label}"
                    )

                    tac_lines.append(
                        f"goto {end_label}"
                    )

                    tac_lines.append(
                        f"{body_label}:"
                    )

                    i += 1

                    if (
                        i < len(lines)
                        and lines[i] == "{"
                    ):
                        i += 1

                    while (
                        i < len(lines)
                        and lines[i] != "}"
                    ):

                        current = lines[i]

                        assignment = re.match(
                            r"^([A-Za-z_][A-Za-z0-9_]*)"
                            r"\s*=\s*(.*);$",
                            current
                        )

                        if assignment:

                            variable = assignment.group(1)
                            expression = assignment.group(2)

                            result = expression_to_tac(
                                expression,
                                tac_lines,
                                temp_counter
                            )

                            tac_lines.append(
                                f"{variable} = {result}"
                            )

                        i += 1

                    tac_lines.append(
                        f"goto {start_label}"
                    )

                    tac_lines.append(
                        f"{end_label}:"
                    )

                    i += 1
                    continue

        # ====================================================
        # NORMAL ASSIGNMENT
        # ====================================================

        assignment = re.match(
            r"^([A-Za-z_][A-Za-z0-9_]*)"
            r"\s*=\s*(.*);$",
            line
        )

        if assignment:

            variable = assignment.group(1)
            expression = assignment.group(2)

            result = expression_to_tac(
                expression,
                tac_lines,
                temp_counter
            )

            tac_lines.append(
                f"{variable} = {result}"
            )

        i += 1

    if not tac_lines:

        return "No Three Address Code generated."

    return "\n".join(tac_lines)


# ============================================================
# QUADRUPLE GENERATION
# ============================================================

def generate_quadruples(tac):

    quadruples = []

    lines = tac.splitlines()

    number = 1

    for line in lines:

        line = line.strip()

        if not line:
            continue

        # ----------------------------------------------------
        # LABEL
        # Example:
        # L1:
        # ----------------------------------------------------

        if line.endswith(":"):

            label = line[:-1]

            quadruples.append({
                "number": number,
                "operator": "LABEL",
                "arg1": "-",
                "arg2": "-",
                "result": label
            })

            number += 1

            continue

        # ----------------------------------------------------
        # IF CONDITION
        # Example:
        # if a > b goto L1
        # ----------------------------------------------------

        match = re.match(
            r"if\s+(.+?)\s*(>=|<=|==|!=|>|<)\s*(.+?)"
            r"\s+goto\s+(L\d+)",
            line
        )

        if match:

            arg1 = match.group(1).strip()
            operator = match.group(2)
            arg2 = match.group(3).strip()
            result = match.group(4)

            quadruples.append({
                "number": number,
                "operator": operator,
                "arg1": arg1,
                "arg2": arg2,
                "result": result
            })

            number += 1

            continue

        # ----------------------------------------------------
        # GOTO
        # ----------------------------------------------------

        match = re.match(
            r"goto\s+(L\d+)",
            line
        )

        if match:

            quadruples.append({
                "number": number,
                "operator": "GOTO",
                "arg1": "-",
                "arg2": "-",
                "result": match.group(1)
            })

            number += 1

            continue

        # ----------------------------------------------------
        # BINARY OPERATION
        # Example:
        # t1 = a + b
        # ----------------------------------------------------

        match = re.match(
            r"(\w+)\s*=\s*(\w+|\d+(?:\.\d+)?)"
            r"\s*([+\-*/])\s*"
            r"(\w+|\d+(?:\.\d+)?)",
            line
        )

        if match:

            result = match.group(1)
            arg1 = match.group(2)
            operator = match.group(3)
            arg2 = match.group(4)

            quadruples.append({
                "number": number,
                "operator": operator,
                "arg1": arg1,
                "arg2": arg2,
                "result": result
            })

            number += 1

            continue

        # ----------------------------------------------------
        # SIMPLE ASSIGNMENT
        # Example:
        # a = t1
        # ----------------------------------------------------

        match = re.match(
            r"(\w+)\s*=\s*(\w+|\d+(?:\.\d+)?)$",
            line
        )

        if match:

            result = match.group(1)
            arg1 = match.group(2)

            quadruples.append({
                "number": number,
                "operator": "=",
                "arg1": arg1,
                "arg2": "-",
                "result": result
            })

            number += 1

            continue

    return quadruples


# ============================================================
# FLASK ROUTE
# ============================================================

@app.route("/", methods=["GET", "POST"])
def index():

    code = ""

    tokens = []

    syntax_result = ""

    semantic_result = ""

    symbol_table = []

    tac_result = ""

    quadruples = []

    if request.method == "POST":

        code = request.form.get(
            "code",
            ""
        )

        # ====================================================
        # EMPTY INPUT
        # ====================================================

        if not code.strip():

            syntax_result = "Please enter C code."

        else:

            # =================================================
            # LEXICAL ANALYSIS
            # =================================================

            tokens = lexical_analysis(code)

            # =================================================
            # SYMBOL TABLE
            # =================================================

            symbol_table = generate_symbol_table(code)

            # =================================================
            # CHECK PARSER
            # =================================================

            if not os.path.exists(PARSER):

                syntax_result = (
                    "Parser not found.\n\n"
                    "Run:\n\n"
                    "bison -d parser.y\n"
                    "flex lexer.l\n"
                    "gcc parser.tab.c lex.yy.c "
                    "-o output/parser"
                )

                semantic_result = (
                    "Semantic analysis cannot be performed."
                )

                tac_result = (
                    "Three Address Code cannot be generated."
                )

            else:

                try:

                    # =========================================
                    # RUN PARSER
                    # =========================================

                    process = subprocess.run(
                        [PARSER],
                        input=code,
                        text=True,
                        capture_output=True,
                        cwd=BASE_DIR,
                        timeout=10
                    )

                    parser_output = process.stdout.strip()
                    parser_error = process.stderr.strip()

                    # =========================================
                    # SYNTAX ANALYSIS
                    # =========================================

                    if (
                        "Syntax analysis successful!"
                        in parser_output
                    ):

                        syntax_result = (
                            "Syntax analysis successful!"
                        )

                        # =====================================
                        # SEMANTIC ANALYSIS
                        # =====================================

                        semantic_result = (
                            semantic_analysis(code)
                        )

                        # =====================================
                        # TAC
                        # =====================================

                        if (
                            semantic_result
                            == "✓ No semantic errors"
                        ):

                            tac_result = generate_tac(code)

                            # ================================
                            # QUADRUPLES
                            # ================================

                            quadruples = generate_quadruples(
                                tac_result
                            )

                        else:

                            tac_result = (
                                "Three Address Code is not "
                                "generated because semantic "
                                "analysis failed."
                            )

                    else:

                        syntax_result = "Syntax error."

                        if parser_output:

                            syntax_result += (
                                "\n\n"
                                + parser_output
                            )

                        if parser_error:

                            syntax_result += (
                                "\n\n"
                                + parser_error
                            )

                        semantic_result = (
                            "Semantic analysis is not "
                            "performed because syntax "
                            "analysis failed."
                        )

                        tac_result = (
                            "Three Address Code is not "
                            "generated because syntax "
                            "analysis failed."
                        )

                except subprocess.TimeoutExpired:

                    syntax_result = (
                        "Parser timeout.\n\n"
                        "Check lexer.l and parser.y."
                    )

                    semantic_result = (
                        "Semantic analysis not performed."
                    )

                    tac_result = (
                        "Three Address Code not generated."
                    )

                except Exception as e:

                    syntax_result = (
                        f"Error: {str(e)}"
                    )

                    semantic_result = (
                        "Semantic analysis not performed."
                    )

                    tac_result = (
                        "Three Address Code not generated."
                    )

    # ========================================================
    # RENDER PAGE
    # ========================================================

    return render_template(
        "index.html",
        code=code,
        tokens=tokens,
        syntax_result=syntax_result,
        semantic_result=semantic_result,
        symbol_table=symbol_table,
        tac_result=tac_result,
        quadruples=quadruples,
        result=syntax_result
    )


# ============================================================
# START FLASK
# ============================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5001,
        debug=True
    )