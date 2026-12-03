/-
  First translation of Kruskal's algorithm (Moravia, step 3.1).
  A close transliteration of the original code: the reachability search keeps
  a `frontier` (nodes still to visit) and a `seen` list (nodes already visited).
  Lean cannot prove that `reach` terminates, so it is marked `partial`.
  It runs, and the tests pass, but nothing can be proved about it.
  Kruskal.lean is the version after the termination refactoring (Moravia, step 3.2).
-/
namespace MstFirst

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

/-- The neighbours of node `n`, one per edge of `n`. -/
def neighbours (n : String) (g : Graph) : List String := (g.filter (touches n)).map (other n)

/--
  Is `target` reachable from a node of `frontier`, using the edges of `g`?
  Breadth-first search: `seen` holds the nodes already expanded, so that a cycle
  in `g` does not make the search loop forever.
-/
partial def reach (g : Graph) (target : String) (frontier : List String) (seen : List String) : Bool :=
  match frontier with
  | [] => false
  | n :: rest =>
    if n == target then true
    else if seen.contains n then reach g target rest seen
    else reach g target (rest ++ neighbours n g) (n :: seen)

def connected (g : Graph) (x y : String) : Bool := reach g y [x] []

/-- Add the edges by increasing weight, skipping an edge whose ends are already connected. -/
def kruskal (g : Graph) : Graph :=
  (sortByWeight g).foldl (fun tree e => if connected tree e.a e.b then tree else tree ++ [e]) []

def weight (g : Graph) : Int := g.foldl (fun s e => s + e.w) 0

-- The manual tests, translated. `#guard` runs them at compile time.
def triangle : Graph := [⟨"A", "B", 3⟩, ⟨"C", "B", 4⟩, ⟨"C", "A", 5⟩]

#guard weight (kruskal triangle) == 7
#guard kruskal triangle == [⟨"A", "B", 3⟩, ⟨"C", "B", 4⟩]
#guard kruskal [⟨"A", "B", 3⟩, ⟨"A", "B", 5⟩] == [⟨"A", "B", 3⟩]           -- parallel edges
#guard weight (kruskal [⟨"A", "B", 0⟩, ⟨"B", "C", -2⟩, ⟨"A", "C", -1⟩]) == -3
#guard kruskal [] == []
#guard connected triangle "A" "C"
#guard !connected [⟨"A", "B", 1⟩] "A" "C"

end MstFirst
