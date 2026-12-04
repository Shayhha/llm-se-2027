/-
  A test oracle built on the verified implementation.
  `t` is a minimum spanning tree of `g` iff it is a spanning tree of `g`
  and it weighs as much as `kruskal g`, which kruskal_minimum proves minimal.
-/
import Mst.Kruskal

namespace Mst

/-- The same edge, possibly with its ends swapped. -/
def sameEdge (e f : Edge) : Bool :=
  e.w == f.w && ((e.a == f.a && e.b == f.b) || (e.a == f.b && e.b == f.a))

def checkMst (g t : Graph) : Except String Unit := do
  unless t.all (fun e => g.any (sameEdge e)) do
    throw "the candidate uses an edge that is not in the graph"
  match nodes g with
  | [] => unless t.isEmpty do throw "the graph has no nodes, the candidate has edges"
  | x :: xs =>
    unless (x :: xs).all (connected t x) do throw "the candidate does not span the graph"
    unless t.length + 1 == (x :: xs).length do
      throw s!"a spanning tree has {xs.length} edges, the candidate has {t.length}"
  unless weight t == weight (kruskal g) do
    throw s!"the candidate weighs {weight t}, a minimum spanning tree weighs {weight (kruskal g)}"

def parseEdge (line : String) : Option Edge :=
  match (line.splitOn " ").filter (· ≠ "") with
  | [a, b, w] => w.toInt?.map fun w => ⟨a, b, w⟩
  | _ => none

end Mst
