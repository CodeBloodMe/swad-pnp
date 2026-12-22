import Optical
namespace Optical

def fast : List Pt := [(0,1),(1,1),(2,1)]
def slow (s : Bool) : List Pt :=
  [(-1,2),(0,2),(1,2),if s then (1,0) else (-1,1)]
def tokens (s : Bool) : List Pt := fast ++ fast.map opp ++ slow s
def token (x : Pt) : Pt := if key x ∈ fast then x else key x

theorem geometry (s : Bool) :
    (tokens s).length = 10 ∧ (tokens s).Nodup ∧
    (∀ x ∈ fast ++ fast.map opp, token x = x) ∧
    (∀ d ∈ slow s, token d = d ∧ token (opp d) = d) ∧
    (∀ d ∈ fast ++ slow s, d ∈ (family s).map Test.d) := by
  cases s <;> decide

theorem siteSurvival (s : Bool) (bad drop : List Pt)
    (bound : bad.length + drop.length ≤ 9) :
    (∃ x ∈ fast ++ fast.map opp, x ∉ bad ++ drop) ∨
    (∃ d ∈ slow s, d ∉ bad ++ drop ∧ opp d ∉ bad ++ drop) := by
  obtain ⟨len,nd,f,h,_⟩ := geometry s
  apply Classical.byContradiction
  intro contra
  have sub : ∀ x ∈ tokens s, x ∈ (bad ++ drop).map token := by
    intro x hx
    rcases List.mem_append.mp hx with m | m
    · have a : x ∈ bad ++ drop := Classical.byContradiction fun b => contra (.inl ⟨x,m,b⟩)
      exact List.mem_map.mpr ⟨x,a,f x m⟩
    · by_cases b : x ∈ bad ++ drop
      · exact List.mem_map.mpr ⟨x,b,(h x m).1⟩
      · have a : opp x ∈ bad ++ drop :=
          Classical.byContradiction fun c => contra (.inr ⟨x,m,b,c⟩)
        exact List.mem_map.mpr ⟨opp x,a,(h x m).2⟩
  have l := size_bound _ _ nd sub
  simp only [List.length_map,List.length_append,len] at l
  omega

theorem anySide (s : Bool) (bad drop : List Pt)
    (bound : bad.length + drop.length ≤ 13) :
    ∃ t ∈ family s, valid s t ∧
      (t.d ∉ bad ++ drop ∨ opp t.d ∉ bad ++ drop) := by
  obtain ⟨t,m,v,_,h⟩ := surviveSide s (bad ++ drop) [] (by simp; omega)
  exact ⟨t,m,v,h⟩

#print axioms geometry
#print axioms siteSurvival
#print axioms anySide
end Optical
