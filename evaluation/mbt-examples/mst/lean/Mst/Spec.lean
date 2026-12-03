/-
  The specification: what "minimum spanning tree" means, written independently of
  the implementation, and the theorems that connect the two.
  Reading these statements is the human's job (Moravia, step 3.3):
  if a statement is wrong, its proof is meaningless.
-/
import Mst.Kruskal

namespace Mst

/-- `x` and `y` are joined by a path of edges of `g`. Edges can be used in both directions. -/
inductive Joined (g : Graph) : String → String → Prop
  | refl (x : String) : Joined g x x
  | fwd {z : String} (e : Edge) : e ∈ g → Joined g e.b z → Joined g e.a z
  | bwd {z : String} (e : Edge) : e ∈ g → Joined g e.a z → Joined g e.b z

/-- Every two nodes of `g` are joined. -/
def Connected (g : Graph) : Prop := ∀ x ∈ nodes g, ∀ y ∈ nodes g, Joined g x y

/-- `t` joins every two nodes of `g`. -/
def Spans (t g : Graph) : Prop := ∀ x ∈ nodes g, ∀ y ∈ nodes g, Joined t x y

/-- A connected graph with one edge fewer than nodes has no cycle. -/
def IsTree (t : Graph) : Prop := Connected t ∧ (t = [] ∨ t.length + 1 = (nodes t).length)

def IsSpanningTree (t g : Graph) : Prop := (∀ e ∈ t, e ∈ g) ∧ Spans t g ∧ IsTree t

/-- The executable check agrees with the specification of paths. -/
theorem connected_iff_joined (g : Graph) (x y : String) :
    connected g x y = true ↔ Joined g x y := by
  sorry

theorem kruskal_subgraph (g : Graph) : ∀ e ∈ kruskal g, e ∈ g := by
  sorry

theorem kruskal_spanning (g : Graph) (h : Connected g) : Spans (kruskal g) g := by
  sorry

theorem kruskal_tree (g : Graph) (h : Connected g) : IsTree (kruskal g) := by
  sorry

theorem kruskal_minimum (g : Graph) (h : Connected g) (t : Graph) (ht : IsSpanningTree t g) :
    weight (kruskal g) ≤ weight t := by
  sorry

end Mst
