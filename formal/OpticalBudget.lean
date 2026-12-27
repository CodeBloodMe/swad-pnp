import Std

/- Two-budget theorem, discrete reduction. No decidable real arithmetic is
needed. R is ≤ on ascending ratios, ≥ on descending ratios. In particular
ties are never charged as violations. -/
namespace Optical.Budget
variable {α : Type} (R : α → α → Prop) [DecidableRel R]

def failures (t : α) : List α → Nat
  | [] => 0
  | x :: xs => if R t x then failures t xs else failures t xs + 1

theorem noneFail (t : α) (xs : List α) (h : ∀ x ∈ xs, R t x) :
    failures R t xs = 0 := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    rw [failures, if_pos (h a (by simp))]
    exact ih fun x hx => h x (List.mem_cons_of_mem a hx)

-- The zero-based index is absent when the entire list can be discarded.
theorem cutoff (tr : ∀ a b c, R a b → R b c → R a c)
    (t : α) (xs : List α) (s : xs.Pairwise R) (k : Nat) :
    failures R t xs ≤ k ↔ ∀ x, xs[k]? = some x → R t x := by
  induction xs generalizing k with
  | nil => simp [failures]
  | cons a xs ih =>
    obtain ⟨h,hs⟩ := List.pairwise_cons.mp s
    by_cases e : R t a
    · have all : ∀ x ∈ a :: xs, R t x := by
        intro x m
        rcases List.mem_cons.mp m with eq | m
        · exact eq.symm ▸ e
        · exact tr t a x e (h x m)
      rw [noneFail R t _ all]
      exact iff_of_true (Nat.zero_le _) (fun x hx => all x (List.mem_of_getElem? hx))
    · cases k with
      | zero => simp [failures, e]
      | succ k => simpa [failures,e] using ih hs k

-- Common-cap elimination. 'le' is the cap order, 'j' its binary join.
-- x,y already include their center scales. lim is the tight-site limit.
theorem common {ι : Type} (le : α → α → Prop) [DecidableRel le]
    (tr : ∀ a b c, le a b → le b c → le a c)
    (j : α → α → α) (left : ∀ a b, le a (j a b)) (right : ∀ a b, le b (j a b))
    (least : ∀ a b c, le a c → le b c → le (j a b) c)
    (lim : α → α) (infl : ∀ a, le a (lim a))
    (x y : ι → α) (G F : ι → Prop) :
    (∃ h : ι → α, ∀ i, le (x i) (h i) ∧ le (y i) (h i) ∧
      (¬ G i → le (h i) (lim (x i))) ∧ (¬ F i → le (h i) (lim (y i)))) ↔
    (∀ i, (¬ G i → le (y i) (lim (x i))) ∧ (¬ F i → le (x i) (lim (y i)))) := by
  constructor
  · rintro ⟨h,H⟩ i
    obtain ⟨a,b,c,d⟩ := H i
    exact ⟨fun p => tr _ _ _ b (c p), fun p => tr _ _ _ a (d p)⟩
  · intro H
    exact ⟨fun i => j (x i) (y i), fun i =>
      ⟨left _ _, right _ _, fun p => least _ _ _ (infl _) ((H i).1 p),
       fun p => least _ _ _ ((H i).2 p) (infl _)⟩⟩

#print axioms common
#print axioms cutoff
end Optical.Budget
