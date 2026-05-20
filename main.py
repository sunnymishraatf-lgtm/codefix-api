import os
import re
import ast
import json
import jsbeautifier
import black
import autopep8
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uvicorn

app = FastAPI(title="CodeFix API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class FixRequest(BaseModel):
    code: str
    language: Optional[str] = None

class FixResponse(BaseModel):
    code: str
    language: str
    fixes_applied: list
    status: str

def detect_language(code: str, hint: Optional[str] = None) -> str:
    if hint:
        return hint.lower()
    if re.search(r'\bdef\s+\w+\s*\(|import\s+\w+|print\s*\(|class\s+\w+\s*\(?', code):
        return "python"
    if re.search(r'\bfunction\s+\w+\s*\(|const\s+\w+\s*=|let\s+\w+\s*=|var\s+\w+\s*=|=>|document\.|console\.', code):
        return "javascript"
    if re.search(r'<html|<div|<script|<style|</\w+>', code, re.I):
        return "html"
    if re.search(r'\{[\s\S]*?\}[\s\S]*?\w+\s*:\s*[\w#]', code):
        return "css"
    if re.search(r'\b(public\s+)?(class|interface|void|static|System\.out)', code):
        return "java"
    if re.search(r'#include|int\s+main\s*\(|printf\s*\(|cout\s*<<', code):
        return "cpp"
    if re.search(r'package\s+main|func\s+\w+\s*\(|fmt\.Print', code):
        return "go"
    if re.search(r'fn\s+\w+\s*\(|let\s+mut\s+|println!\s*\(|use\s+std::', code):
        return "rust"
    if re.search(r'SELECT|INSERT|UPDATE|DELETE|CREATE\s+TABLE|FROM\s+\w+', code, re.I):
        return "sql"
    return "plaintext"

def fix_brackets(code: str) -> tuple:
    fixes = []
    stack = []
    pairs = {'(': ')', '[': ']', '{': '}', '<': '>'}
    closes = {')', ']', '}', '>'}
    result = list(code)
    for i, ch in enumerate(code):
        if ch in pairs:
            stack.append((ch, i))
        elif ch in closes:
            if stack and pairs.get(stack[-1][0]) == ch:
                stack.pop()
            else:
                fixes.append(f"Removed unmatched closing bracket at position {i}")
                result[i] = ''
    while stack:
        open_ch, pos = stack.pop()
        fixes.append(f"Added missing closing bracket for {open_ch} at position {pos}")
        result.append(pairs[open_ch])
    return ''.join(result), fixes

def fix_python(code: str) -> tuple:
    fixes = []
    try:
        ast.parse(code)
    except SyntaxError as e:
        fixes.append(f"Syntax error detected: {e.msg} at line {e.lineno}")
        lines = code.split('\n')
        if e.lineno and e.lineno <= len(lines):
            line = lines[e.lineno - 1]
            stripped = line.strip()
            if stripped and not stripped.endswith(':') and stripped.startswith(('def ', 'class ', 'if ', 'else:', 'elif ', 'for ', 'while ', 'try:', 'except', 'finally:', 'with ')):
                lines[e.lineno - 1] = line.rstrip() + ':'
                fixes.append("Added missing colon")
        code = '\n'.join(lines)
    try:
        code = autopep8.fix_code(code, options={'max_line_length': 100, 'aggressive': 1})
        fixes.append("Applied autopep8 formatting")
    except Exception:
        pass
    try:
        code = black.format_str(code, mode=black.Mode(line_length=100))
        fixes.append("Applied black formatting")
    except Exception:
        pass
    return code, fixes

def fix_javascript(code: str) -> tuple:
    fixes = []
    opts = jsbeautifier.default_options()
    opts.indent_size = 2
    opts.max_preserve_newlines = 2
    try:
        code = jsbeautifier.beautify(code, opts)
        fixes.append("Applied JS beautification")
    except Exception as e:
        fixes.append(f"JS beautify warning: {str(e)}")
    lines = code.split('\n')
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.endswith(('{', '}', ';', ',', '(', ')', '[', ']', '//', '/*', '*/', '*', '`')):
            if re.match(r'^\s*(const|let|var|function|return|throw|if|else|for|while|do|switch|case|break|continue|try|catch|finally|class|import|export|default|async|await|yield|new|delete|typeof|instanceof|in|of)\b', stripped):
                if not stripped.endswith(';') and not stripped.endswith('{') and not stripped.endswith('}'):
                    line = line.rstrip() + ';'
                    fixes.append("Added missing semicolon")
        new_lines.append(line)
    code = '\n'.join(new_lines)
    return code, fixes

def fix_html(code: str) -> tuple:
    fixes = []
    tags = re.findall(r'<([a-zA-Z][a-zA-Z0-9]*)[^>]*?>', code)
    closes = re.findall(r'</([a-zA-Z][a-zA-Z0-9]*)>', code)
    for tag in tags:
        if tag not in ['img', 'br', 'hr', 'input', 'meta', 'link', 'area', 'base', 'col', 'embed', 'param', 'source', 'track', 'wbr']:
            if closes.count(tag) < tags.count(tag):
                code += f'\n</{tag}>'
                fixes.append(f"Added missing closing tag </{tag}>")
    return code, fixes

def fix_css(code: str) -> tuple:
    fixes = []
    code = re.sub(r'([^{])\s*$', r'\1', code, flags=re.M)
    code = re.sub(r'([a-zA-Z0-9])\s*\{', r'\1 {', code)
    code = re.sub(r'\}\s*([a-zA-Z.#\[])', r'}\n\1', code)
    fixes.append("Normalized CSS formatting")
    return code, fixes

def fix_sql(code: str) -> tuple:
    fixes = []
    keywords = ['SELECT', 'FROM', 'WHERE', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER', 'ON', 'GROUP', 'ORDER', 'BY', 'HAVING', 'LIMIT', 'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE', 'CREATE', 'TABLE', 'ALTER', 'DROP', 'INDEX', 'UNION', 'ALL']
    for kw in keywords:
        code = re.sub(rf'\b{kw}\b', kw, code, flags=re.I)
    code = re.sub(r';\s*$', ';', code.strip())
    if not code.endswith(';'):
        code += ';'
        fixes.append("Added missing semicolon")
    fixes.append("Normalized SQL keywords and formatting")
    return code, fixes

def fix_generic(code: str) -> tuple:
    fixes = []
    code = code.replace('\r\n', '\n').replace('\r', '\n')
    code = re.sub(r'\n{3,}', '\n\n', code)
    code, bracket_fixes = fix_brackets(code)
    fixes.extend(bracket_fixes)
    code = re.sub(r'[ \t]+\n', '\n', code)
    fixes.append("Normalized whitespace")
    return code, fixes

@app.post("/fix", response_model=FixResponse)
async def fix_code(request: FixRequest):
    if not request.code or not request.code.strip():
        raise HTTPException(status_code=400, detail="No code provided")

    lang = detect_language(request.code, request.language)
    all_fixes = []

    if lang == "python":
        code, fixes = fix_python(request.code)
    elif lang == "javascript":
        code, fixes = fix_javascript(request.code)
    elif lang == "html":
        code, fixes = fix_html(request.code)
    elif lang == "css":
        code, fixes = fix_css(request.code)
    elif lang == "sql":
        code, fixes = fix_sql(request.code)
    else:
        code, fixes = fix_generic(request.code)

    all_fixes.extend(fixes)

    if lang in ["java", "cpp", "go", "rust"]:
        code, generic_fixes = fix_generic(code)
        all_fixes.extend(generic_fixes)
        all_fixes.append(f"Applied {lang} generic formatting")

    return FixResponse(
        code=code,
        language=lang,
        fixes_applied=all_fixes,
        status="success" if all_fixes else "no_fixes_needed"
    )

@app.get("/health")
async def health():
    return {"status": "ok", "service": "CodeFix API"}

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
