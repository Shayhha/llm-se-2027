"""Two oracles for "is this a minimum spanning tree?"."""
import os
import subprocess
from itertools import combinations

from mst.kruskal import Graph, weight, nodes
from mst.spec import is_subgraph, is_tree, spans

# Built with `lake build` in ../lean: .lake/build/bin/mst-oracle
LEAN_ORACLE = os.environ.get("MST_ORACLE")


def brute_force_min_weight(g: Graph) -> int:
    """Small-scope model: try every set of |V|-1 edges. Exponential, so for tiny graphs only."""
    k = max(len(nodes(g)) - 1, 0)
    return min(weight(t) for t in combinations(g, k) if spans(t, g) and is_tree(t))


def lean_oracle(g: Graph, t: Graph) -> tuple[bool, str]:
    """The verified oracle: kruskal_minimum makes it exact on graphs of any size."""
    text = "\n".join(f"{e.a} {e.b} {e.w}" for e in g) + "\n---\n" + "\n".join(f"{e.a} {e.b} {e.w}" for e in t) + "\n"
    out = subprocess.run([LEAN_ORACLE], input=text, capture_output=True, text=True, check=False)
    return out.returncode == 0, out.stdout.strip()


def is_mst_brute_force(g: Graph, t: Graph) -> bool:
    return is_subgraph(t, g) and spans(t, g) and is_tree(t) and weight(t) == brute_force_min_weight(g)
