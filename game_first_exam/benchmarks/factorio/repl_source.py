"""Accept Python game actions without giving submissions the FLE process's permissions."""
import ast

# The upstream REPL also exposes Python internals. Only these game tools and
# data constructors cross the public boundary. General Python runs in Harbor.
TOOLS = frozenset("""
can_place_entity connect_entities craft_item extract_item get_connection_amount
get_entities get_entity get_prototype_recipe get_research_progress get_resource_patch
harvest_resource insert_item inspect_inventory launch_rocket move_to nearest
nearest_buildable pickup_entity place_entity place_entity_next_to rotate_entity
set_entity_recipe set_research shift_entity sleep
""".split())
CALLS = TOOLS | frozenset("""
Position BoundingBox BuildingBox print abs bool dict enumerate float int len list max min
range reversed round sorted str sum tuple zip
""".split())
ENUMS = {"Prototype", "Resource", "Direction", "Technology", "RecipeName"}
EXCEPTIONS = {"Exception", "ValueError", "KeyError", "TypeError", "RuntimeError"}
PUBLIC_NAMES = CALLS | ENUMS | EXCEPTIONS
DATA_FIELDS = frozenset("""
x y id name position direction status prototype energy health amount bounding_box
center left_top right_bottom pickup_position drop_position input_position output_position
connection_points fuel inventory ingredients products recipe width height
""".split())
DATA_METHODS = {"append", "get", "items", "keys", "values"}
SYNTAX = (
    ast.Module, ast.Expr, ast.Assign, ast.AugAssign, ast.Name, ast.Load, ast.Store,
    ast.Constant, ast.List, ast.Tuple, ast.Dict, ast.Subscript, ast.Slice,
    ast.Attribute, ast.Call, ast.keyword, ast.For, ast.If, ast.Break, ast.Continue,
    ast.Pass, ast.Try, ast.ExceptHandler, ast.Assert, ast.BinOp, ast.UnaryOp,
    ast.Compare, ast.BoolOp, ast.IfExp, ast.JoinedStr, ast.FormattedValue,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.USub,
    ast.UAdd, ast.Not, ast.And, ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE,
    ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.Is, ast.IsNot,
)


def validate_source(source, variables):
    try:
        nodes = list(ast.walk(ast.parse(source)))
    except (SyntaxError, RecursionError) as error:
        raise ValueError(f"Invalid FLE Python source: {error}") from error
    assigned = {node.id for node in nodes if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
    assigned.update(node.name for node in nodes if isinstance(node, ast.ExceptHandler) and node.name)
    if any(name.startswith("_") for name in assigned) or assigned & PUBLIC_NAMES:
        raise ValueError("Cannot assign private or reserved FLE names")
    readable = PUBLIC_NAMES | variables | assigned
    for node in nodes:
        if not isinstance(node, SYNTAX):
            raise ValueError(f"{type(node).__name__} belongs in your local control script")
        if isinstance(node, ast.Name) and node.id not in readable:
            raise ValueError(f"Unknown FLE name: {node.id}")
        if isinstance(node, ast.Attribute):
            enum = isinstance(node.value, ast.Name) and node.value.id in ENUMS
            if not isinstance(node.ctx, ast.Load) or node.attr.startswith("_") or (
                not enum and node.attr not in DATA_FIELDS | DATA_METHODS
            ):
                raise ValueError(f"Unavailable FLE data attribute: {node.attr}")
        if isinstance(node, ast.Call):
            func = node.func
            if not (isinstance(func, ast.Name) and func.id in CALLS or
                    isinstance(func, ast.Attribute) and func.attr in DATA_METHODS):
                raise ValueError("Only FLE tools, data operations and approved built-ins can be called")
        if isinstance(node, ast.keyword) and (node.arg is None or node.arg.startswith("_")):
            raise ValueError("Pass named FLE tool arguments explicitly")
    return assigned
