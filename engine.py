"""Minimal workflow engine: runs a JSON-defined DAG of blocks.

The graph model mirrors visual drag-and-drop workflow builders (such as Sim,
https://github.com/simstudioai/sim): nodes are typed blocks, edges carry each
block's output dict into its downstream blocks' input dict.
"""
from __future__ import annotations

import json
from collections import defaultdict, deque
from typing import Any, Callable, Dict

from blocks import REGISTRY


class Workflow:
    def __init__(self, spec: Dict[str, Any]):
        self.name = spec.get("name", "workflow")
        self.nodes = {n["id"]: n for n in spec["nodes"]}
        self.edges = spec.get("edges", [])
        self._validate()

    @classmethod
    def from_file(cls, path: str) -> "Workflow":
        with open(path, "r", encoding="utf-8") as fh:
            return cls(json.load(fh))

    def _validate(self) -> None:
        for e in self.edges:
            for end in ("from", "to"):
                if e[end] not in self.nodes:
                    raise ValueError(f"edge references unknown node: {e[end]}")
        for n in self.nodes.values():
            if n["block"] not in REGISTRY:
                raise ValueError(f"unknown block type: {n['block']}")

    def _topo_order(self) -> list[str]:
        indeg: Dict[str, int] = {nid: 0 for nid in self.nodes}
        out: Dict[str, list[str]] = defaultdict(list)
        for e in self.edges:
            out[e["from"]].append(e["to"])
            indeg[e["to"]] += 1
        queue = deque(sorted(nid for nid, d in indeg.items() if d == 0))
        order: list[str] = []
        while queue:
            nid = queue.popleft()
            order.append(nid)
            for nxt in out[nid]:
                indeg[nxt] -= 1
                if indeg[nxt] == 0:
                    queue.append(nxt)
        if len(order) != len(self.nodes):
            raise ValueError("workflow graph contains a cycle")
        return order

    def run(self, params: Dict[str, Any], log: Callable[[str], None] = print) -> Dict[str, Dict[str, Any]]:
        """Execute all nodes in dependency order; return {node_id: output_dict}."""
        upstream: Dict[str, list[str]] = defaultdict(list)
        for e in self.edges:
            upstream[e["to"]].append(e["from"])
        results: Dict[str, Dict[str, Any]] = {}
        for nid in self._topo_order():
            node = self.nodes[nid]
            inputs: Dict[str, Any] = dict(params)
            for up in upstream[nid]:
                inputs.update(results[up])
            log(f"[engine] running node '{nid}' (block={node['block']})")
            results[nid] = REGISTRY[node["block"]](inputs, node.get("config", {}))
        return results
