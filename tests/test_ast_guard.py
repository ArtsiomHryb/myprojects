import ast
from pathlib import Path
import pytest
from core.graph.state import GraphState


def _dict_keys(d: ast.Dict) -> set:
    return {
        k.value for k in d.keys
        if isinstance(k, ast.Constant) and isinstance(k.value, str)
    }


def _resolve_name_in_func(func: ast.FunctionDef, name: str) -> ast.Dict | None:
    for stmt in func.body:
        if isinstance(stmt, ast.Assign):
            for t in stmt.targets:
                if isinstance(t, ast.Name) and t.id == name:
                    if isinstance(stmt.value, ast.Dict):
                        return stmt.value
    return None


def _top_level_return_keys(func: ast.FunctionDef) -> set:
    keys = set()
    for stmt in func.body:
        if not isinstance(stmt, ast.Return) or stmt.value is None:
            continue
        val = stmt.value
        if isinstance(val, ast.Dict):
            keys |= _dict_keys(val)
        elif isinstance(val, ast.Name):
            d = _resolve_name_in_func(func, val.id)
            if d is not None:
                keys |= _dict_keys(d)
        elif isinstance(val, ast.Call):
            for kw in val.keywords:
                if kw.arg == "update" and isinstance(kw.value, ast.Name):
                    d = _resolve_name_in_func(func, kw.value.id)
                    if d is not None:
                        keys |= _dict_keys(d)
                elif kw.arg == "update" and isinstance(kw.value, ast.Dict):
                    keys |= _dict_keys(kw.value)
    return keys


def test_all_node_keys_declared_in_graph_state():
    valid = set(GraphState.__annotations__.keys())
    errors = []
    for f in Path("core").rglob("*.py"):
        tree = ast.parse(f.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name.endswith("_node"):
                keys = _top_level_return_keys(node)
                for k in keys:
                    if k not in valid:
                        errors.append(f"{f}::{node.name} -> unknown key '{k}'")
    assert not errors, "Узлы возвращают ключи вне GraphState:\n" + "\n".join(errors)


def test_supervisor_no_messages_in_update():
    tree = ast.parse(Path("core/graph/supervisor.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "supervisor_node":
            for stmt in node.body:
                if isinstance(stmt, ast.Assign):
                    for t in stmt.targets:
                        if isinstance(t, ast.Name) and stmt.value.__class__ is ast.Dict:
                            for k in stmt.value.keys:
                                if isinstance(k, ast.Constant) and k.value == "messages":
                                    pytest.fail(
                                        f"supervisor_node присваивает '{t.id}' с ключом 'messages' — "
                                        "это вызовет дублирование истории через operator.add!"
                                    )


def test_accumulative_fields_use_operator_add():
    hints = GraphState.__annotations__
    for field in ("messages", "bounded_evidence"):
        hint = hints[field]
        assert "Annotated" in str(hint), (
            f"Поле {field} должно быть Annotated[list, operator.add], "
            f"иначе параллельные ветви дадут недетерминизм"
        )
