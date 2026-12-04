-- A program: Lean is a functional programming language.
def sumList : List Nat → Nat
  | [] => 0
  | x :: xs => x + sumList xs

#eval sumList [1, 2, 3]          -- 6
#guard sumList [1, 2, 3] == 6    -- a test, run at compile time

-- A theorem about the program, for every input, and its proof.
theorem sumList_append (xs ys : List Nat) :
    sumList (xs ++ ys) = sumList xs + sumList ys := by
  induction xs with
  | nil => simp [sumList]
  | cons x xs ih => simp [sumList, ih, Nat.add_assoc]

theorem sumList_singleton (x : Nat) :
    sumList [x] = x := by
  simp [sumList]

theorem sumList_cons (x : Nat) (xs : List Nat) :
    sumList (x :: xs) = x + sumList xs := by
  simp [sumList]

theorem sumList_reverse (xs : List Nat) :
    sumList (xs.reverse) = sumList xs := by
  induction xs with
  | nil => simp [sumList]
  | cons x xs ih =>
    simp [sumList, List.reverse_cons, sumList_append, ih, Nat.add_comm]

#guard [].foldl (· + ·) 6 == 6
#guard [6].foldl (· + ·) 0 == 6

-- foldl carries an accumulator, so the induction hypothesis must hold
-- for every accumulator, not just 0: generalize it.
theorem foldl_add_eq (acc : Nat) (xs : List Nat) :
    xs.foldl (· + ·) acc = acc + sumList xs := by
  induction xs generalizing acc with
  | nil => simp [sumList]
  | cons x xs ih => simp [sumList, List.foldl, ih, Nat.add_assoc]

theorem sumList_map (f : Nat → Nat) (xs : List Nat) :
    sumList (xs.map f) = (xs.map f).foldl (· + ·) 0 := by
  simp [foldl_add_eq]

-- An additive function maps 0 to 0:  f 0 = f (0 + 0) = f 0 + f 0.
theorem additive_zero (f : Nat → Nat)
    (hadd : ∀ a b, f (a + b) = f a + f b) : f 0 = 0 := by
  have h := hadd 0 0
  simp at h      -- h : f 0 = f 0 + f 0  becomes  h : f 0 = 0
  exact h

-- An additive function commutes with sumList.
theorem sumList_map_additive (f : Nat → Nat)
    (hadd : ∀ a b, f (a + b) = f a + f b) (xs : List Nat) :
    sumList (xs.map f) = f (sumList xs) := by
  induction xs with
  | nil => simp [sumList, additive_zero f hadd]
  | cons x xs ih => simp [sumList, ih, hadd]
