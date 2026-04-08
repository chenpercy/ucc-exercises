from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class Node:
    value: str
    left: Optional["Node"] = None
    right: Optional["Node"] = None
    parent: Optional["Node"] = None


class TreeWalker:
    def __init__(self, level_order_csv: str) -> None:
        """Parse a level-order CSV string and build searchable tree state."""
        tokens = [t.strip() for t in level_order_csv.split(",")]
        self.root = self._build_tree(tokens)
        self.index = self._index_nodes(self.root)

    def _build_tree(self, tokens: List[str]) -> Optional[Node]:
        """Construct a binary tree from level-order tokens (empty token = null)."""
        if not tokens or tokens[0] == "":
            return None
        root = Node(tokens[0])
        q = deque([root])
        i = 1
        while q and i < len(tokens):
            cur = q.popleft()
            if i < len(tokens):
                if tokens[i] != "":
                    cur.left = Node(tokens[i], parent=cur)
                    q.append(cur.left)
                i += 1
            if i < len(tokens):
                if tokens[i] != "":
                    cur.right = Node(tokens[i], parent=cur)
                    q.append(cur.right)
                i += 1
        return root

    def _index_nodes(self, root: Optional[Node]) -> Dict[str, Node]:
        """Create value->node lookup for O(1) route endpoint access."""
        index: Dict[str, Node] = {}
        if not root:
            return index
        q = deque([root])
        while q:
            node = q.popleft()
            index[node.value] = node
            if node.left:
                q.append(node.left)
            if node.right:
                q.append(node.right)
        return index

    def route(self, start: str, end: str) -> str:
        """Return path from start to end using '上', '左', and '右' steps."""
        if start not in self.index or end not in self.index:
            raise KeyError("start or end node not found")
        s = self.index[start]
        t = self.index[end]
        lca = self._lca(s, t)
        up_steps = self._steps_to_ancestor(s, lca)
        down_steps = self._steps_from_ancestor(lca, t)
        return "".join(["上"] * up_steps + down_steps)

    def _lca(self, a: Node, b: Node) -> Node:
        """Find the lowest common ancestor by walking parent pointers."""
        seen = set()
        cur = a
        while cur:
            seen.add(id(cur))
            cur = cur.parent
        cur = b
        while cur:
            if id(cur) in seen:
                return cur
            cur = cur.parent
        raise RuntimeError("LCA not found")

    def _steps_to_ancestor(self, node: Node, ancestor: Node) -> int:
        """Count upward moves needed to reach the given ancestor."""
        steps = 0
        cur = node
        while cur is not ancestor:
            cur = cur.parent
            steps += 1
        return steps

    def _steps_from_ancestor(self, ancestor: Node, target: Node) -> List[str]:
        """Build downward directions from ancestor to target node."""
        path: List[str] = []
        cur = target
        while cur is not ancestor:
            p = cur.parent
            if p is None:
                raise RuntimeError("invalid tree")
            path.append("左" if p.left is cur else "右")
            cur = p
        path.reverse()
        return path


def demo() -> None:
    """Show example route queries over a sample tree."""
    walker = TreeWalker("A,B,C,,D,E,F,,,,,,,G")
    print("[Q2]")
    print("B -> F:", walker.route("B", "F"))
    print("E -> D:", walker.route("E", "D"))


if __name__ == "__main__":
    demo()
