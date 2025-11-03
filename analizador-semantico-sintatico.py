#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analizador Léxico, Sintáctico y Semántico
Materia: Compiladores
Lenguaje: Python 3
"""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

# ============================================================
# ANALIZADOR LÉXICO (LEXER)
# ============================================================

@dataclass
class Token:
    """Representa un token del lenguaje"""
    type: str
    value: str
    position: int
    line: int
    
    def __repr__(self):
        return f"Token({self.type:12} | '{self.value:10}' | Línea: {self.line})"


class Lexer:
    """Analizador Léxico - Convierte código fuente en tokens"""
    
    # Patrones de tokens (orden importa)
    TOKEN_PATTERNS = [
        ('KEYWORD',     r'\b(int|float|if|else|while|for|return|void|bool|true|false)\b'),
        ('IDENTIFIER',  r'\b[a-zA-Z_][a-zA-Z0-9_]*\b'),
        ('FLOAT',       r'\b\d+\.\d+\b'),
        ('NUMBER',      r'\b\d+\b'),
        ('COMPARISON',  r'(==|!=|<=|>=|<|>)'),
        ('LOGICAL',     r'(&&|\|\|)'),
        ('OPERATOR',    r'[+\-*/%=]'),
        ('LPAREN',      r'\('),
        ('RPAREN',      r'\)'),
        ('LBRACE',      r'\{'),
        ('RBRACE',      r'\}'),
        ('SEMICOLON',   r';'),
        ('COMMA',       r','),
        ('WHITESPACE',  r'[ \t]+'),
        ('NEWLINE',     r'\n'),
        ('COMMENT',     r'//.*'),
    ]
    
    def __init__(self):
        self.tokens: List[Token] = []
        self.errors: List[str] = []
    
    def tokenize(self, code: str) -> List[Token]:
        """Convierte el código fuente en una lista de tokens"""
        self.tokens = []
        self.errors = []
        
        pos = 0
        line = 1
        
        while pos < len(code):
            matched = False
            
            # Intentar emparejar con cada patrón
            for token_type, pattern in self.TOKEN_PATTERNS:
                regex = re.compile(pattern)
                match = regex.match(code, pos)
                
                if match:
                    value = match.group(0)
                    
                    # Ignorar espacios y comentarios, pero contar líneas
                    if token_type == 'NEWLINE':
                        line += 1
                    elif token_type not in ['WHITESPACE', 'COMMENT']:
                        self.tokens.append(Token(token_type, value, pos, line))
                    
                    pos = match.end()
                    matched = True
                    break
            
            if not matched:
                self.errors.append(f"Línea {line}: Carácter no reconocido '{code[pos]}'")
                pos += 1
        
        return self.tokens
    
    def print_tokens(self):
        """Imprime todos los tokens encontrados"""
        print("\n" + "="*60)
        print("ANÁLISIS LÉXICO - TOKENS ENCONTRADOS")
        print("="*60)
        print(f"Total de tokens: {len(self.tokens)}\n")
        
        for i, token in enumerate(self.tokens, 1):
            print(f"{i:3}. {token}")
        
        if self.errors:
            print(f"\n⚠️  Errores léxicos: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")


# ============================================================
# ANALIZADOR SINTÁCTICO (PARSER)
# ============================================================

class ASTNode:
    """Nodo del Árbol de Sintaxis Abstracta"""
    def __init__(self, node_type: str, **kwargs):
        self.type = node_type
        self.__dict__.update(kwargs)
    
    def __repr__(self, level=0):
        indent = "  " * level
        attrs = {k: v for k, v in self.__dict__.items() if k != 'type'}
        result = f"{indent}{self.type}"
        
        for key, value in attrs.items():
            if isinstance(value, list):
                result += f"\n{indent}  {key}:"
                for item in value:
                    if isinstance(item, ASTNode):
                        result += f"\n{item.__repr__(level + 2)}"
                    else:
                        result += f"\n{indent}    {item}"
            elif isinstance(value, ASTNode):
                result += f"\n{indent}  {key}:\n{value.__repr__(level + 2)}"
            else:
                result += f"\n{indent}  {key}: {value}"
        
        return result


class Parser:
    """Analizador Sintáctico - Construye el AST"""
    
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.errors: List[str] = []
    
    def current(self) -> Optional[Token]:
        """Obtiene el token actual"""
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None
    
    def peek(self, offset=1) -> Optional[Token]:
        """Mira adelante sin consumir"""
        idx = self.pos + offset
        return self.tokens[idx] if idx < len(self.tokens) else None
    
    def advance(self):
        """Avanza al siguiente token"""
        self.pos += 1
    
    def expect(self, token_type: str, value: Optional[str] = None) -> Optional[Token]:
        """Espera un token específico"""
        token = self.current()
        if not token:
            self.errors.append(f"Se esperaba {token_type} pero se encontró fin de archivo")
            return None
        
        if token.type != token_type or (value and token.value != value):
            expected = token_type + (f" '{value}'" if value else '')
            self.errors.append(
                f"Línea {token.line}: Se esperaba {expected} pero se encontró {token.type} '{token.value}'"
            )
            return None
        
        self.advance()
        return token
    
    def parse(self) -> ASTNode:
        """Punto de entrada del parser"""
        statements = []
        
        while self.pos < len(self.tokens):
            stmt = self.parse_statement()
            if stmt:
                statements.append(stmt)
        
        return ASTNode('Program', body=statements, errors=self.errors)
    
    def parse_statement(self):
        """Parsea una declaración"""
        token = self.current()
        if not token:
            return None
        
        # Declaraciones de variables
        if token.type == 'KEYWORD' and token.value in ['int', 'float', 'bool']:
            return self.parse_declaration()
        
        # Estructuras de control
        if token.type == 'KEYWORD':
            if token.value == 'if':
                return self.parse_if()
            elif token.value == 'while':
                return self.parse_while()
            elif token.value == 'for':
                return self.parse_for()
            elif token.value == 'return':
                return self.parse_return()
        
        # Asignación
        if token.type == 'IDENTIFIER':
            next_token = self.peek()
            if next_token and next_token.value == '=':
                return self.parse_assignment()
        
        self.errors.append(f"Línea {token.line}: Token inesperado '{token.value}'")
        self.advance()
        return None
    
    def parse_declaration(self):
        """Parsea una declaración de variable: int x = 10;"""
        type_token = self.current()
        self.advance()
        
        id_token = self.expect('IDENTIFIER')
        if not id_token:
            return None
        
        init = None
        if self.current() and self.current().value == '=':
            self.advance()
            init = self.parse_expression()
        
        self.expect('SEMICOLON')
        
        return ASTNode('Declaration',
                      dataType=type_token.value,
                      identifier=id_token.value,
                      init=init,
                      line=type_token.line)
    
    def parse_assignment(self):
        """Parsea una asignación: x = 20;"""
        id_token = self.current()
        self.advance()
        
        self.expect('OPERATOR', '=')
        expr = self.parse_expression()
        self.expect('SEMICOLON')
        
        return ASTNode('Assignment',
                      identifier=id_token.value,
                      value=expr,
                      line=id_token.line)
    
    def parse_if(self):
        """Parsea un if statement"""
        if_token = self.current()
        self.advance()
        
        self.expect('LPAREN')
        condition = self.parse_expression()
        self.expect('RPAREN')
        self.expect('LBRACE')
        
        body = []
        while self.current() and self.current().type != 'RBRACE':
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
        
        self.expect('RBRACE')
        
        # Else opcional
        else_body = None
        if self.current() and self.current().value == 'else':
            self.advance()
            self.expect('LBRACE')
            else_body = []
            while self.current() and self.current().type != 'RBRACE':
                stmt = self.parse_statement()
                if stmt:
                    else_body.append(stmt)
            self.expect('RBRACE')
        
        return ASTNode('IfStatement',
                      condition=condition,
                      body=body,
                      else_body=else_body,
                      line=if_token.line)
    
    def parse_while(self):
        """Parsea un while loop"""
        while_token = self.current()
        self.advance()
        
        self.expect('LPAREN')
        condition = self.parse_expression()
        self.expect('RPAREN')
        self.expect('LBRACE')
        
        body = []
        while self.current() and self.current().type != 'RBRACE':
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
        
        self.expect('RBRACE')
        
        return ASTNode('WhileStatement',
                      condition=condition,
                      body=body,
                      line=while_token.line)
    
    def parse_for(self):
        """Parsea un for loop: for (int i = 0; i < 10; i = i + 1)"""
        for_token = self.current()
        self.advance()
        
        self.expect('LPAREN')
        init = self.parse_declaration() if self.current().type == 'KEYWORD' else self.parse_assignment()
        condition = self.parse_expression()
        self.expect('SEMICOLON')
        update = self.parse_assignment_expr()
        self.expect('RPAREN')
        self.expect('LBRACE')
        
        body = []
        while self.current() and self.current().type != 'RBRACE':
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
        
        self.expect('RBRACE')
        
        return ASTNode('ForStatement',
                      init=init,
                      condition=condition,
                      update=update,
                      body=body,
                      line=for_token.line)
    
    def parse_assignment_expr(self):
        """Parsea asignación sin punto y coma (para for loops)"""
        id_token = self.current()
        self.advance()
        self.expect('OPERATOR', '=')
        expr = self.parse_expression()
        return ASTNode('Assignment', identifier=id_token.value, value=expr, line=id_token.line)
    
    def parse_return(self):
        """Parsea un return statement"""
        return_token = self.current()
        self.advance()
        
        value = None
        if self.current() and self.current().type != 'SEMICOLON':
            value = self.parse_expression()
        
        self.expect('SEMICOLON')
        
        return ASTNode('ReturnStatement', value=value, line=return_token.line)
    
    def parse_expression(self):
        """Parsea una expresión (con operadores lógicos)"""
        left = self.parse_comparison()
        
        while self.current() and self.current().type == 'LOGICAL':
            op = self.current()
            self.advance()
            right = self.parse_comparison()
            left = ASTNode('LogicalExpression',
                          operator=op.value,
                          left=left,
                          right=right)
        
        return left
    
    def parse_comparison(self):
        """Parsea comparaciones"""
        left = self.parse_arithmetic()
        
        while self.current() and self.current().type == 'COMPARISON':
            op = self.current()
            self.advance()
            right = self.parse_arithmetic()
            left = ASTNode('ComparisonExpression',
                          operator=op.value,
                          left=left,
                          right=right)
        
        return left
    
    def parse_arithmetic(self):
        """Parsea expresiones aritméticas"""
        left = self.parse_term()
        
        while self.current() and self.current().type == 'OPERATOR' and self.current().value in ['+', '-']:
            op = self.current()
            self.advance()
            right = self.parse_term()
            left = ASTNode('BinaryExpression',
                          operator=op.value,
                          left=left,
                          right=right)
        
        return left
    
    def parse_term(self):
        """Parsea términos (*, /)"""
        left = self.parse_factor()
        
        while self.current() and self.current().type == 'OPERATOR' and self.current().value in ['*', '/', '%']:
            op = self.current()
            self.advance()
            right = self.parse_factor()
            left = ASTNode('BinaryExpression',
                          operator=op.value,
                          left=left,
                          right=right)
        
        return left
    
    def parse_factor(self):
        """Parsea factores (números, identificadores, paréntesis)"""
        token = self.current()
        
        if not token:
            self.errors.append("Se esperaba una expresión pero se encontró fin de archivo")
            return None
        
        # Números
        if token.type in ['NUMBER', 'FLOAT']:
            self.advance()
            return ASTNode('Literal', value=float(token.value), dataType='float' if '.' in token.value else 'int')
        
        # Booleanos
        if token.type == 'KEYWORD' and token.value in ['true', 'false']:
            self.advance()
            return ASTNode('Literal', value=token.value == 'true', dataType='bool')
        
        # Identificadores
        if token.type == 'IDENTIFIER':
            self.advance()
            return ASTNode('Identifier', name=token.value)
        
        # Expresiones entre paréntesis
        if token.type == 'LPAREN':
            self.advance()
            expr = self.parse_expression()
            self.expect('RPAREN')
            return expr
        
        self.errors.append(f"Línea {token.line}: Token inesperado en expresión '{token.value}'")
        self.advance()
        return None
    
    def print_ast(self, ast: ASTNode):
        """Imprime el AST"""
        print("\n" + "="*60)
        print("ANÁLISIS SINTÁCTICO - AST (Árbol de Sintaxis Abstracta)")
        print("="*60)
        print(ast)
        
        if self.errors:
            print(f"\n⚠️  Errores sintácticos: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")


# ============================================================
# ANALIZADOR SEMÁNTICO
# ============================================================

class SemanticAnalyzer:
    """Analizador Semántico - Verifica la semántica del programa"""
    
    def __init__(self, ast: ASTNode):
        self.ast = ast
        self.symbol_table: Dict[str, Dict[str, Any]] = {}
        self.errors: List[str] = []
        self.warnings: List[str] = []
    
    def analyze(self):
        """Realiza el análisis semántico completo"""
        self.analyze_node(self.ast)
        return self.errors
    
    def analyze_node(self, node):
        """Analiza un nodo del AST recursivamente"""
        if not node:
            return
        
        if node.type == 'Program':
            for stmt in node.body:
                self.analyze_node(stmt)
        
        elif node.type == 'Declaration':
            # Verificar si la variable ya fue declarada
            if node.identifier in self.symbol_table:
                self.errors.append(
                    f"Línea {node.line}: Variable '{node.identifier}' ya fue declarada"
                )
            else:
                # Agregar a la tabla de símbolos
                self.symbol_table[node.identifier] = {
                    'type': node.dataType,
                    'initialized': node.init is not None,
                    'line': node.line,
                    'used': False
                }
            
            # Analizar inicialización
            if node.init:
                init_type = self.analyze_node(node.init)
                # Verificar compatibilidad de tipos
                if init_type and not self.are_compatible_types(node.dataType, init_type):
                    self.errors.append(
                        f"Línea {node.line}: Tipo incompatible en inicialización de '{node.identifier}'. "
                        f"Se esperaba {node.dataType} pero se obtuvo {init_type}"
                    )
        
        elif node.type == 'Assignment':
            # Verificar que la variable exista
            if node.identifier not in self.symbol_table:
                self.errors.append(
                    f"Línea {node.line}: Variable '{node.identifier}' no ha sido declarada"
                )
            else:
                var_type = self.symbol_table[node.identifier]['type']
                value_type = self.analyze_node(node.value)
                
                # Verificar compatibilidad de tipos
                if value_type and not self.are_compatible_types(var_type, value_type):
                    self.errors.append(
                        f"Línea {node.line}: Tipo incompatible en asignación a '{node.identifier}'. "
                        f"Se esperaba {var_type} pero se obtuvo {value_type}"
                    )
                
                self.symbol_table[node.identifier]['initialized'] = True
        
        elif node.type == 'IfStatement':
            condition_type = self.analyze_node(node.condition)
            if condition_type and condition_type != 'bool':
                self.warnings.append(
                    f"Línea {node.line}: La condición del 'if' debería ser booleana, se obtuvo {condition_type}"
                )
            
            for stmt in node.body:
                self.analyze_node(stmt)
            
            if node.else_body:
                for stmt in node.else_body:
                    self.analyze_node(stmt)
        
        elif node.type == 'WhileStatement':
            condition_type = self.analyze_node(node.condition)
            if condition_type and condition_type != 'bool':
                self.warnings.append(
                    f"Línea {node.line}: La condición del 'while' debería ser booleana, se obtuvo {condition_type}"
                )
            
            for stmt in node.body:
                self.analyze_node(stmt)
        
        elif node.type == 'ForStatement':
            self.analyze_node(node.init)
            condition_type = self.analyze_node(node.condition)
            if condition_type and condition_type != 'bool':
                self.warnings.append(
                    f"Línea {node.line}: La condición del 'for' debería ser booleana"
                )
            self.analyze_node(node.update)
            
            for stmt in node.body:
                self.analyze_node(stmt)
        
        elif node.type == 'ReturnStatement':
            if node.value:
                return self.analyze_node(node.value)
        
        elif node.type in ['BinaryExpression', 'LogicalExpression', 'ComparisonExpression']:
            left_type = self.analyze_node(node.left)
            right_type = self.analyze_node(node.right)
            
            # Determinar el tipo de resultado
            if node.type == 'ComparisonExpression' or node.type == 'LogicalExpression':
                return 'bool'
            elif left_type == 'float' or right_type == 'float':
                return 'float'
            else:
                return 'int'
        
        elif node.type == 'Identifier':
            if node.name not in self.symbol_table:
                self.errors.append(
                    f"Variable '{node.name}' no ha sido declarada"
                )
                return None
            
            # Marcar como usada
            self.symbol_table[node.name]['used'] = True
            
            # Advertir si no está inicializada
            if not self.symbol_table[node.name]['initialized']:
                self.warnings.append(
                    f"Variable '{node.name}' podría no estar inicializada"
                )
            
            return self.symbol_table[node.name]['type']
        
        elif node.type == 'Literal':
            return node.dataType
        
        return None
    
    def are_compatible_types(self, expected: str, actual: str) -> bool:
        """Verifica si dos tipos son compatibles"""
        if expected == actual:
            return True
        # Permitir int -> float
        if expected == 'float' and actual == 'int':
            return True
        return False
    
    def check_unused_variables(self):
        """Verifica variables no utilizadas"""
        for var_name, info in self.symbol_table.items():
            if not info['used']:
                self.warnings.append(
                    f"Línea {info['line']}: Variable '{var_name}' declarada pero nunca usada"
                )
    
    def print_results(self):
        """Imprime los resultados del análisis semántico"""
        print("\n" + "="*60)
        print("ANÁLISIS SEMÁNTICO")
        print("="*60)
        
        # Tabla de símbolos
        print("\n📋 TABLA DE SÍMBOLOS:")
        print("-" * 60)
        print(f"{'Variable':<15} {'Tipo':<10} {'Inicializada':<15} {'Usada':<10} {'Línea'}")
        print("-" * 60)
        
        for var_name, info in self.symbol_table.items():
            init_status = "✓ Sí" if info['initialized'] else "✗ No"
            used_status = "✓ Sí" if info['used'] else "✗ No"
            print(f"{var_name:<15} {info['type']:<10} {init_status:<15} {used_status:<10} {info['line']}")
        
        print("-" * 60)
        
        # Advertencias
        if self.warnings:
            print(f"\n⚠️  Advertencias semánticas: {len(self.warnings)}")
            for warning in self.warnings:
                print(f"   - {warning}")
        
        # Errores
        if self.errors:
            print(f"\n❌ Errores semánticos: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
        else:
            print("\n✅ No se encontraron errores semánticos")


# ============================================================
# COMPILADOR PRINCIPAL
# ============================================================

class Compiler:
    """Compilador completo que integra todos los analizadores"""
    
    def __init__(self):
        self.lexer = Lexer()
        self.parser = None
        self.semantic = None
    
    def compile(self, code: str):
        """Compila el código fuente"""
        print("\n" + "="*60)
        print("COMPILADOR - ANÁLISIS COMPLETO")
        print("="*60)
        print(f"\n📝 Código fuente ({len(code)} caracteres, {code.count(chr(10)) + 1} líneas)")
        
        # Fase 1: Análisis Léxico
        tokens = self.lexer.tokenize(code)
        self.lexer.print_tokens()
        
        if self.lexer.errors:
            print("\n❌ Compilación detenida por errores léxicos")
            return False
        
        # Fase 2: Análisis Sintáctico
        self.parser = Parser(tokens)
        ast = self.parser.parse()
        self.parser.print_ast(ast)
        
        if self.parser.errors:
            print("\n❌ Compilación detenida por errores sintácticos")
            return False
        
        # Fase 3: Análisis Semántico
        self.semantic = SemanticAnalyzer(ast)
        self.semantic.analyze()
        self.semantic.check_unused_variables()
        self.semantic.print_results()
        
        # Resumen final
        print("\n" + "="*60)
        print("RESUMEN DE COMPILACIÓN")
        print("="*60)
        
        total_errors = len(self.lexer.errors) + len(self.parser.errors) + len(self.semantic.errors)
        total_warnings = len(self.semantic.warnings)
        
        print(f"✓ Tokens procesados: {len(tokens)}")
        print(f"✓ Declaraciones en AST: {len(ast.body)}")
        print(f"✓ Variables en tabla de símbolos: {len(self.semantic.symbol_table)}")
        print(f"⚠️  Advertencias: {total_warnings}")
        print(f"❌ Errores: {total_errors}")
        
        if total_errors == 0:
            print("\n🎉 ¡COMPILACIÓN EXITOSA!")
            return True
        else:
            print("\n❌ COMPILACIÓN FALLIDA")
            return False


# ============================================================
# PROGRAMA PRINCIPAL
# ============================================================

def main():
    """Función principal del programa"""
    
    # Código de ejemplo
    example_code = """
// Programa de ejemplo
int x = 10;
int y = 20;
float resultado = 0.0;

// Operaciones aritméticas
int suma = x + y;
int producto = x * y;

// Estructura condicional
if (suma > 25) {
    resultado = suma * 2.5;
    int temporal = 100;
}

// Bucle while
int contador = 0;
while (contador < 5) {
    contador = contador + 1;
}

// Bucle for
for (int i = 0; i < 10; i = i + 1) {
    int valor = i * 2;
}

// Expresiones complejas
bool condicion = (x > 5) && (y < 30);
if (condicion) {
    float division = suma / 2.0;
}
"""
    
    print("="*60)
    print("ANALIZADOR LÉXICO, SINTÁCTICO Y SEMÁNTICO")
    print("Materia: Compiladores")
    print("="*60)
    
    # Crear el compilador
    compiler = Compiler()
    
    print("\n¿Deseas usar el código de ejemplo? (s/n): ", end="")
    choice = input().strip().lower()
    
    if choice == 's' or choice == '':
        print("\n🔄 Usando código de ejemplo...")
        code = example_code
    else:
        print("\n📝 Ingresa tu código (escribe 'FIN' en una línea para terminar):")
        lines = []
        while True:
            try:
                line = input()
                if line.strip() == 'FIN':
                    break
                lines.append(line)
            except EOFError:
                break
        code = '\n'.join(lines)
    
    # Compilar
    compiler.compile(code)
    
    print("\n¿Deseas compilar otro código? (s/n): ", end="")
    again = input().strip().lower()
    
    if again == 's':
        main()


if __name__ == "__main__":
    main()