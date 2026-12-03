/-
  Kruskal's algorithm with reachability instead of union-find,
  as in the Brown CSCI 0190 "MST" and "Return to Moravia" assignments.
  Plain Lean 4, no Mathlib.
  This is the version after the termination refactoring. The first translation,
  with `frontier` and `seen` and a `partial` reach, is in KruskalFirst.lean.
-/
namespace Mst

structure Edge where
  a : String
  b : String
  w : Int
deriving Repr, DecidableEq

abbrev Graph := List Edge

def touches (n : String) (e : Edge) : Bool := e.a == n || e.b == n

def other (n : String) (e : Edge) : String := if e.a == n then e.b else e.a

/-- Stable insertion sort by weight. -/
def insertByWeight (e : Edge) : Graph → Graph
  | [] => [e]
  | f :: fs => if e.w ≤ f.w then e :: f :: fs else f :: insertByWeight e fs

def sortByWeight : Graph → Graph
  | [] => []
  | e :: es => insertByWeight e (sortByWeight es)

/-- The graph without the edges of node `n`. -/
def dropNode (n : String) (g : Graph) : Graph := g.filter (fun e => !touches n e)

/-- The neighbours of node `n`, one per edge of `n`. -/
def neighbours (n : String) (g : Graph) : List String := (g.filter (touches n)).map (other n)

theorem dropNode_neighbours_length (n : String) (g : Graph) :
    (dropNode n g).length + (neighbours n g).length = g.length := by
  induction g with
  | nil => rfl
  | cons e es ih =>
    simp only [dropNode, neighbours, List.length_map] at *
    cases h : touches n e <;> simp [h] <;> omega

/--
  Is `target` reachable from a node of `frontier`, using the edges of `g`?
  Termination (Moravia, step 3.2): when a node leaves the frontier, all its edges
  leave the graph. The frontier grows by exactly the number of edges removed,
  and loses the node itself, so `g.length + frontier.length` decreases by one.
  This also makes a `seen` list unnecessary.
-/
def reach (target : String) : Graph → List String → Bool
  | _, [] => false
  | g, n :: rest =>
    if n == target then true
    else reach target (dropNode n g) (rest ++ neighbours n g)
termination_by g frontier => g.length + frontier.length
decreasing_by
  have := dropNode_neighbours_length n g
  simp only [List.length_append, List.length_cons]
  omega

def connected (g : Graph) (x y : String) : Bool := reach y g [x]

/-- Add the edges by increasing weight, skipping an edge whose ends are already connected. -/
def kruskal (g : Graph) : Graph :=
  (sortByWeight g).foldl (fun tree e => if connected tree e.a e.b then tree else tree ++ [e]) []

def weight (g : Graph) : Int := g.foldl (fun s e => s + e.w) 0

def nodes (g : Graph) : List String := (g.flatMap fun e => [e.a, e.b]).eraseDups

-- The manual tests, translated (Moravia, step 3.1). `#guard` runs them at compile time.
def triangle : Graph := [⟨"A", "B", 3⟩, ⟨"C", "B", 4⟩, ⟨"C", "A", 5⟩]

#guard weight (kruskal triangle) == 7
#guard kruskal triangle == [⟨"A", "B", 3⟩, ⟨"C", "B", 4⟩]
#guard kruskal [⟨"A", "B", 3⟩, ⟨"A", "B", 5⟩] == [⟨"A", "B", 3⟩]           -- parallel edges
#guard weight (kruskal [⟨"A", "B", 0⟩, ⟨"B", "C", -2⟩, ⟨"A", "C", -1⟩]) == -3
#guard kruskal [] == []
#guard connected triangle "A" "C"
#guard !connected [⟨"A", "B", 1⟩] "A" "C"

end Mst
