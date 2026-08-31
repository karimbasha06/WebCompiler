%{
#include <stdio.h>
#include <stdlib.h>

int yylex(void);
void yyerror(const char *s);

%}

/* =========================
   TOKENS
   ========================= */

%token INT
%token FLOAT
%token CHAR

%token IF
%token ELSE
%token WHILE
%token RETURN

%token IDENTIFIER
%token NUMBER

%token ASSIGN
%token PLUS
%token MINUS
%token MULTIPLY
%token DIVIDE

%token GREATER
%token LESS
%token GREATER_EQUAL
%token LESS_EQUAL
%token EQUAL
%token NOT_EQUAL

%token LPAREN
%token RPAREN

%token LBRACE
%token RBRACE

%token SEMICOLON

%%

/* =========================
   PROGRAM
   ========================= */

program:
        statements
        ;

/* =========================
   STATEMENTS
   ========================= */

statements:
        statements statement
      | statement
        ;

statement:
        declaration
      | assignment
      | if_statement
      | while_statement
      | return_statement
      ;

/* =========================
   DECLARATION
   ========================= */

declaration:
        INT IDENTIFIER ASSIGN NUMBER SEMICOLON
      | FLOAT IDENTIFIER ASSIGN NUMBER SEMICOLON
      | CHAR IDENTIFIER ASSIGN NUMBER SEMICOLON
      ;

/* =========================
   ASSIGNMENT
   ========================= */

assignment:
        IDENTIFIER ASSIGN expression SEMICOLON
        ;

/* =========================
   IF - ELSE
   ========================= */

if_statement:
        IF LPAREN condition RPAREN
        LBRACE statements RBRACE
        ELSE
        LBRACE statements RBRACE
        ;

/* =========================
   WHILE
   ========================= */

while_statement:
        WHILE LPAREN condition RPAREN
        LBRACE statements RBRACE
        ;

/* =========================
   CONDITION
   ========================= */

condition:
        expression GREATER expression
      | expression LESS expression
      | expression GREATER_EQUAL expression
      | expression LESS_EQUAL expression
      | expression EQUAL expression
      | expression NOT_EQUAL expression
      ;

/* =========================
   RETURN
   ========================= */

return_statement:
        RETURN SEMICOLON
      | RETURN NUMBER SEMICOLON
      | RETURN IDENTIFIER SEMICOLON
      ;

/* =========================
   EXPRESSION
   ========================= */

expression:
        expression PLUS term
      | expression MINUS term
      | term
      ;

/* =========================
   TERM
   ========================= */

term:
        term MULTIPLY factor
      | term DIVIDE factor
      | factor
      ;

/* =========================
   FACTOR
   ========================= */

factor:
        IDENTIFIER
      | NUMBER
      | LPAREN expression RPAREN
      ;

%%

/* =========================
   ERROR FUNCTION
   ========================= */

void yyerror(const char *s)
{
    printf("Syntax error: %s\n", s);
}

/* =========================
   MAIN FUNCTION
   ========================= */

int main()
{
    printf("\n");
    printf("====================================\n");
    printf("          SYNTAX ANALYZER\n");
    printf("====================================\n");

    if (yyparse() == 0)
    {
        printf("Syntax analysis successful!\n");
    }

    return 0;
}