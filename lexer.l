%{
#include <stdio.h>
#include "parser.tab.h"
%}

%%

"int"                   { printf("KEYWORD\t\tint\n"); return INT; }
"float"                 { printf("KEYWORD\t\tfloat\n"); return FLOAT; }
"char"                  { printf("KEYWORD\t\tchar\n"); return CHAR; }

"if"                    { printf("KEYWORD\t\tif\n"); return IF; }
"else"                  { printf("KEYWORD\t\telse\n"); return ELSE; }
"while"                 { printf("KEYWORD\t\twhile\n"); return WHILE; }
"return"                { printf("KEYWORD\t\treturn\n"); return RETURN; }

">="                    { printf("GREATER_EQUAL\t>=\n"); return GREATER_EQUAL; }
"<="                    { printf("LESS_EQUAL\t<=\n"); return LESS_EQUAL; }
"=="                    { printf("EQUAL\t\t==\n"); return EQUAL; }
"!="                    { printf("NOT_EQUAL\t!=\n"); return NOT_EQUAL; }

">"                     { printf("GREATER\t\t>\n"); return GREATER; }
"<"                     { printf("LESS\t\t<\n"); return LESS; }

"="                     { printf("ASSIGN\t\t=\n"); return ASSIGN; }
"+"                     { printf("PLUS\t\t+\n"); return PLUS; }
"-"                     { printf("MINUS\t\t-\n"); return MINUS; }
"*"                     { printf("MULTIPLY\t*\n"); return MULTIPLY; }
"/"                     { printf("DIVIDE\t\t/\n"); return DIVIDE; }

"("                     { printf("LPAREN\t\t(\n"); return LPAREN; }
")"                     { printf("RPAREN\t\t)\n"); return RPAREN; }
"{"                     { printf("LBRACE\t\t{\n"); return LBRACE; }
"}"                     { printf("RBRACE\t\t}\n"); return RBRACE; }

";"                     { printf("SEMICOLON\t;\n"); return SEMICOLON; }

[0-9]+                  { printf("NUMBER\t\t%s\n", yytext); return NUMBER; }

[a-zA-Z_][a-zA-Z0-9_]*  { printf("IDENTIFIER\t%s\n", yytext); return IDENTIFIER; }

[ \t\r\n]+              ;

.                       { printf("UNKNOWN\t\t%s\n", yytext); }

%%

int yywrap(void)
{
    return 1;
}