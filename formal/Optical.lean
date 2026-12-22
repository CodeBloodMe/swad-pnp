/- Lean 4.19.0, Init only. Coordinates after a signed permutation.
   Each sector is the positive hull of the two displayed rays. -/
namespace Optical

abbrev Pt := Int × Int
def opp (p : Pt) : Pt := (-p.1, -p.2)
def key (p : Pt) : Pt :=
  if p.2 < 0 ∨ (p.2 = 0 ∧ p.1 < 0) then opp p else p
def dot (p v : Pt) : Int := p.1*v.1 + p.2*v.2
def inside (p : Pt) : Prop :=
  -2 ≤ p.1 ∧ p.1 ≤ 2 ∧ -2 ≤ p.2 ∧ p.2 ≤ 2 ∧ p ≠ (0,0)
instance (p : Pt) : Decidable (inside p) := by unfold inside; infer_instance

structure Test where
  p : Pt
  r : Pt
  d : Pt
  e : Pt
deriving DecidableEq

def valid (s : Bool) (t : Test) : Prop :=
  inside t.p ∧ inside t.r ∧ inside t.d ∧ inside t.e ∧
  t.p.1*t.r.2 ≠ t.r.1*t.p.2 ∧
  2*t.d.1 = t.p.1+t.r.1 ∧ 2*t.d.2 = t.p.2+t.r.2 ∧
  2*t.e.1 = t.p.1-t.r.1 ∧ 2*t.e.2 = t.p.2-t.r.2 ∧
  key t.d = t.d ∧ key (opp t.d) = t.d ∧
  0 ≤ dot t.p (1,2) ∧ 0 ≤ dot t.r (1,2) ∧
  0 ≤ dot t.p (if s then (1,1) else (0,1)) ∧
  0 ≤ dot t.r (if s then (1,1) else (0,1))
instance (s : Bool) (t : Test) : Decidable (valid s t) := by
  unfold valid; infer_instance

def family (s : Bool) : List Test :=
  [⟨(-2,2),(0,2),(-1,2),(-1,0)⟩,
   ⟨(-1,2),(1,2),(0,2),(-1,0)⟩,
   ⟨(0,2),(2,2),(1,2),(-1,0)⟩,
   ⟨(-1,1),(1,1),(0,1),(-1,0)⟩,
   ⟨(0,1),(2,1),(1,1),(-1,0)⟩,
   ⟨(2,0),(2,2),(2,1),(0,-1)⟩,
   if s then ⟨(0,1),(2,-1),(1,0),(-1,1)⟩
   else ⟨(-2,1),(0,1),(-1,1),(-1,0)⟩]

set_option maxRecDepth 4096
set_option maxHeartbeats 2000000

theorem seven (s : Bool) :
    (family s).length = 7 ∧ ((family s).map Test.d).Nodup ∧
    ∀ t ∈ family s, valid s t := by
  cases s <;> decide

-- At (1,3), orient both projections positively. Neither can be zero.
theorem capacity (x y u v a b : Int)
    (hx : -2 ≤ x ∧ x ≤ 2) (hy : -2 ≤ y ∧ y ≤ 2)
    (hu : -2 ≤ u ∧ u ≤ 2) (hv : -2 ≤ v ∧ v ≤ 2)
    (hp : x+3*y > 0) (hr : u+3*v > 0)
    (det : x*v ≠ u*y) (ha : 2*a = x+u) (hb : 2*b = y+v) :
    (b = 1 ∧ -1 ≤ a ∧ a ≤ 2) ∨ (b = 2 ∧ -1 ≤ a ∧ a ≤ 1) := by
  have ne : ¬(x = u ∧ y = v) := by
    rintro ⟨rfl,rfl⟩
    exact det rfl
  have nz : ¬(y = 0 ∧ v = 0) := by
    rintro ⟨rfl,rfl⟩
    simp at det
  omega


theorem size_bound (xs ys : List Pt) (hn : xs.Nodup)
    (h : ∀ x ∈ xs, x ∈ ys) : xs.length ≤ ys.length := by
  induction xs generalizing ys with
  | nil => simp
  | cons x xs ih =>
    have hx := h x (by simp)
    obtain ⟨notin, nt⟩ := List.nodup_cons.mp hn
    have hh : ∀ t ∈ xs, t ∈ ys.erase x := by
      intro t ht
      have ne : t ≠ x := by intro he; subst t; exact notin ht
      exact (List.mem_erase_of_ne ne).mpr (h t (by simp [ht]))
    have hl := ih _ nt hh
    rw [List.length_erase_of_mem hx] at hl
    have hp : 0 < ys.length := List.length_pos_of_mem hx
    simp only [List.length_cons]
    omega

theorem survivePair (s : Bool) (bad drop : List Pt)
    (budget : bad.length + drop.length ≤ 6) :
    ∃ t ∈ family s, valid s t ∧ t.d ∉ bad.map key ∧ t.d ∉ drop := by
  obtain ⟨len,nd,all⟩ := seven s
  apply Classical.byContradiction
  intro h
  have hsub : ∀ d ∈ (family s).map Test.d, d ∈ bad.map key ++ drop := by
    intro d mem
    obtain ⟨t,ht,rfl⟩ := List.mem_map.mp mem
    by_cases m : t.d ∈ bad.map key ++ drop
    · exact m
    · simp only [List.mem_append] at m
      exact False.elim (h ⟨t,ht,all t ht,fun b => m (.inl b),fun b => m (.inr b)⟩)
  have l := size_bound _ _ nd hsub
  simp only [List.length_map,List.length_append,len] at l
  omega

theorem survive (s : Bool) (bad drop : List Pt)
    (hb : bad.length ≤ 3) (hd : drop.length ≤ 3) :
    ∃ t ∈ family s, valid s t ∧ t.d ∉ bad.map key ∧ t.d ∉ drop := by
  exact survivePair s bad drop (by omega)

def sites (s : Bool) : List Pt :=
  let ds := (family s).map Test.d
  ds ++ ds.map opp

theorem fourteen (s : Bool) :
    (sites s).length = 14 ∧ (sites s).Nodup := by
  cases s <;> decide

theorem surviveSide (s : Bool) (bad drop : List Pt)
    (budget : bad.length + 2 * drop.length ≤ 13) :
    ∃ t ∈ family s, valid s t ∧ t.d ∉ drop ∧ (t.d ∉ bad ∨ opp t.d ∉ bad) := by
  apply Classical.byContradiction
  intro h
  have both : ∀ t ∈ family s, t.d ∈ drop ∨ (t.d ∈ bad ∧ opp t.d ∈ bad) := by
    intro t ht
    by_cases d : t.d ∈ drop
    · exact Or.inl d
    · right
      have no := fun E => h ⟨t,ht,(seven s).2.2 t ht,d,E⟩
      exact ⟨Classical.byContradiction (fun b => no (Or.inl b)),
             Classical.byContradiction (fun b => no (Or.inr b))⟩
  have sub : ∀ x ∈ sites s, x ∈ bad ++ (drop ++ drop.map opp) := by
    intro x hx
    simp only [List.mem_append]
    rcases List.mem_append.mp hx with m | m
    · obtain ⟨t,ht,rfl⟩ := List.mem_map.mp m
      rcases both t ht with d | b
      · exact Or.inr (Or.inl d)
      · exact Or.inl b.1
    · obtain ⟨d,hm,rfl⟩ := List.mem_map.mp m
      obtain ⟨t,ht,rfl⟩ := List.mem_map.mp hm
      rcases both t ht with d | b
      · exact Or.inr (Or.inr (List.mem_map.mpr ⟨_,d,rfl⟩))
      · exact Or.inl b.2
  have bound := size_bound _ _ (fourteen s).2 sub
  simp only [(fourteen s).1,List.length_append,List.length_map] at bound
  omega

theorem four (s : Bool) (bad drop : List Pt)
    (hb : bad.length ≤ 4) (hd : drop.length ≤ 4) :
    ∃ t ∈ family s, valid s t ∧ t.d ∉ drop ∧ (t.d ∉ bad ∨ opp t.d ∉ bad) := by
  exact surviveSide s bad drop (by omega)


/- Ordered scalar interface. Instantiate with ordinary real scalars.
   No completeness, topology, decidable real equality or division needed. -/
section
variable {R : Type} [Neg R] [LE R] [Add R] [Mul R] [OfNat R 0] [OfNat R 1]

structure Laws (R : Type) [LE R] [Add R] [Mul R] [Neg R] [OfNat R 0] [OfNat R 1] : Prop where
  refl : ∀ x : R, x ≤ x
  trans : ∀ {x y z : R}, x ≤ y → y ≤ z → x ≤ z
  total : ∀ x y : R, x ≤ y ∨ y ≤ x
  plus : ∀ {x y u v : R}, x ≤ y → u ≤ v → x + u ≤ y + v
  scale : ∀ {x y w : R}, 0 ≤ w → x ≤ y → w*x ≤ w*y
  weight : ∀ {w W e : R}, 0 ≤ e → w ≤ W → w*e ≤ W*e
  dist : ∀ w x e : R, w*(x+e) = w*x+w*e
  shuffle : ∀ a b c d : R, (a+b)+(c+d) = (a+c)+(b+d)
  base : (0 : R) + 0 = 0
  subself : ∀ x : R, x + -x = 0
  mulzero : ∀ x : R, x * 0 = 0
  addzero : ∀ x : R, x + 0 = x
  pos : (0 : R) ≤ 1
  unit : ∀ x : R, 1*x = x
  ratio : ∀ x y : R, 0 ≤ x → x ≤ y → ∃ u : R, 0 ≤ u ∧ u ≤ 1 ∧ u*y = x

def total (f : Nat → R) : Nat → R
  | 0 => 0
  | n+1 => total f n + f n

def weighted (w x : Nat → R) (n : Nat) := total (fun i => w i * x i) n

theorem compareSum (L : Laws R) (w x y : Nat → R) (n : Nat)
    (hw : ∀ i, i < n → 0 ≤ w i) (h : ∀ i, i < n → x i ≤ y i) :
    weighted w x n ≤ weighted w y n := by
  unfold weighted
  induction n with
  | zero => exact L.refl _
  | succ n ih =>
    simp only [total]
    exact L.plus (ih (fun i hi => hw i (by omega)) (fun i hi => h i (by omega)))
      (L.scale (hw n (by omega)) (h n (by omega)))

theorem perturb (L : Laws R) (w x y : Nat → R) (n : Nat) (W δ : R)
    (hd : 0 ≤ δ) (hw : ∀ i, i < n → 0 ≤ w i ∧ w i ≤ W)
    (h : ∀ i, i < n → x i ≤ y i + δ) :
    weighted w x n ≤ weighted w y n + total (fun _ => W*δ) n := by
  unfold weighted
  induction n with
  | zero => simp only [total,L.base]; exact L.refl _
  | succ n ih =>
    simp only [total]
    rw [L.shuffle (total _ n) _ (total _ n)]
    have hs := L.scale (hw n (by omega)).1 (h n (by omega))
    rw [L.dist] at hs
    exact L.plus (ih (fun i hi => hw i (by omega)) (fun i hi => h i (by omega)))
      (L.trans hs (L.plus (L.refl _) (L.weight hd (hw n (by omega)).2)))

def unitBox (a b : R) : Prop :=
  0 ≤ a ∧ a ≤ 1 ∧ 0 ≤ b ∧ b ≤ 1 ∧ (a = 1 ∨ b = 1)

theorem cancel (L : Laws R) (x y : R) (hx : 0 ≤ x) (hy : 0 ≤ y) :
    ∃ a b : R, unitBox a b ∧ a*x = b*y := by
  rcases L.total x y with h | h
  · obtain ⟨u,hu,hu',e⟩ := L.ratio x y hx h
    exact ⟨1,u,⟨L.pos,L.refl _,hu,hu',Or.inl rfl⟩,(L.unit x).trans e.symm⟩
  · obtain ⟨u,hu,hu',e⟩ := L.ratio y x hy h
    exact ⟨u,1,⟨hu,hu',L.pos,L.refl _,Or.inr rfl⟩,e.trans (L.unit y).symm⟩


-- The last four slots are negative lower endpoints. Off-diagonals are
-- repeated, so each weight is a product of two normalized magnitudes.
def endpoint (cap low : Pt → R) (t : Test) (i : Nat) : R :=
  match i with
  | 0 => cap t.p
  | 1 => cap (opp t.p)
  | 2 => cap t.r
  | 3 => cap (opp t.r)
  | 4 | 5 => cap t.e
  | 6 | 7 => cap (opp t.e)
  | 8 | 9 => -low t.d
  | _ => -low (opp t.d)

def allowed (tests : Test → Prop) (weights : Test → (Nat → R) → Prop)
    (cap low : Pt → R) (z : R) (k : Nat) : Prop :=
  ∃ drop : List Pt, drop.length ≤ k ∧
    ∀ t, tests t → key t.d ∉ drop → ∀ w, weights t w →
      z ≤ weighted w (endpoint cap low t) 12

theorem sameKey (p : Pt) : key (opp p) = key p := by
  rcases p with ⟨x,y⟩
  simp only [key,opp,Int.neg_neg]
  split <;> split <;> simp <;> omega

theorem clean (bad : List Pt) (d : Pt) (h : key d ∉ bad.map key)
    (e : key (opp d) = key d) : d ∉ bad ∧ opp d ∉ bad := by
  constructor
  · intro hd; exact h (List.mem_map.mpr ⟨d,hd,rfl⟩)
  · intro hd; exact h (List.mem_map.mpr ⟨opp d,hd,e⟩)

theorem protection (L : Laws R) (tests : Test → Prop)
    (weights : Test → (Nat → R) → Prop) (cap low m : Pt → R) (c : R)
    (bad : List Pt) (k : Nat) (hb : bad.length ≤ k)
    (upper : ∀ p, m p ≤ cap p) (lower : ∀ p, p ∉ bad → -m p ≤ -low p)
    (positive : ∀ t w, weights t w → ∀ i, i < 12 → 0 ≤ w i)
    (optical : ∀ t, tests t → ∀ w, weights t w →
      c ≤ weighted w (endpoint m m t) 12) :
    allowed tests weights cap low c k := by
  refine ⟨bad.map key, by simpa using hb, ?_⟩
  intro t ht kept w hw
  obtain ⟨h1,h2⟩ := clean bad t.d kept (sameKey t.d)
  apply L.trans (optical t ht w hw)
  apply compareSum L _ _ _ _ (positive t w hw)
  intro i _
  unfold endpoint
  split <;> first | apply upper | exact lower _ h1 | exact lower _ h2

-- Analytic interface: for a co-oriented offset pair, the centered
-- projections are nonnegative. A cancelling square touches the reference
-- and has normalized coefficients in [0,W].
structure Model (R : Type) [LE R] [Add R] [Mul R] [Neg R] [OfNat R 0] [OfNat R 1]
    (s : Bool) (tests : Test → Prop) (weights : Test → (Nat → R) → Prop)
    (ref : Pt → R) (c W : R) where
  proj : Pt → R
  covers : ∀ t, valid s t → tests t
  sign : ∀ p, 0 ≤ dot p (1,2) → 0 ≤ dot p (if s then (1,1) else (0,1)) → 0 ≤ proj p
  square : ∀ t, valid s t → ∀ a b : R, unitBox a b →
    ∃ (w : Nat → R) (scale : R), weights t w ∧
      (∀ i, i < 12 → 0 ≤ w i ∧ w i ≤ W) ∧
      weighted w (endpoint ref ref t) 12 =
        c + scale * ((a * proj t.p + -(b * proj t.r)) * (a * proj t.p + -(b * proj t.r)))

theorem linear (L : Laws R) (s : Bool) (tests : Test → Prop)
    (weights : Test → (Nat → R) → Prop) (cap low ref : Pt → R)
    (c W δ z : R) (model : Model R s tests weights ref c W)
    (bad : List Pt) (k : Nat) (hb : bad.length ≤ k) (hk : k ≤ 3)
    (hd : 0 ≤ δ) (upper : ∀ p, cap p ≤ ref p + δ)
    (lower : ∀ p, p ∉ bad → -low p ≤ -ref p + δ)
    (accept : allowed tests weights cap low z k) :
    z ≤ c + total (fun _ => W*δ) 12 := by
  obtain ⟨drop,hdrop,pass⟩ := accept
  obtain ⟨t,_,v,good,kept⟩ := survive s bad drop (by omega) (by omega)
  have key1 : key t.d = t.d := by unfold valid at v; exact v.2.2.2.2.2.2.2.2.2.1
  have key2 : key (opp t.d) = t.d := by unfold valid at v; exact v.2.2.2.2.2.2.2.2.2.2.1
  obtain ⟨h1,h2⟩ := clean bad t.d (by rw [key1]; exact good) (key2.trans key1.symm)
  have rays := v.2.2.2.2.2.2.2.2.2.2.2
  have x := model.sign t.p rays.1 rays.2.2.1
  have y := model.sign t.r rays.2.1 rays.2.2.2
  obtain ⟨a,b,box,eq⟩ := cancel L _ _ x y
  obtain ⟨w,r,hw,bounds,contact⟩ := model.square t v a b box
  rw [eq,L.subself,L.mulzero,L.mulzero,L.addzero] at contact
  apply L.trans (pass t (model.covers t v) (by rw [key1]; exact kept) w hw)
  rw [← contact]
  apply perturb L _ _ _ _ _ _ hd bounds
  intro i _
  unfold endpoint
  split <;> first | apply upper | exact lower _ h1 | exact lower _ h2

end
#print axioms seven
#print axioms capacity
#print axioms survivePair
#print axioms survive
#print axioms surviveSide
#print axioms four
#print axioms protection
#print axioms linear
end Optical
