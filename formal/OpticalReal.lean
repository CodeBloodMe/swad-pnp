import Optical
import Mathlib.Analysis.SpecialFunctions.Exp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.NormNum

namespace Optical
noncomputable section
open Real
set_option maxHeartbeats 4000000
set_option maxRecDepth 4096

theorem realLaws : Laws ℝ where
  refl := le_refl
  trans := le_trans
  total := le_total
  plus := add_le_add
  scale := fun h e => mul_le_mul_of_nonneg_left e h
  weight := fun h e => mul_le_mul_of_nonneg_right e h
  dist := mul_add
  shuffle := fun _ _ _ _ => by ring
  base := add_zero _
  subself := add_neg_cancel
  mulzero := mul_zero
  addzero := add_zero
  pos := zero_le_one
  unit := one_mul
  ratio := by
    intro x y hx hy
    rcases eq_or_lt_of_le (hx.trans hy) with h|h
    · exact ⟨0, le_rfl, zero_le_one, by linarith [zero_mul y]⟩
    · exact ⟨x/y, div_nonneg hx h.le, (div_le_one h).mpr hy, div_mul_cancel₀ _ h.ne'⟩

abbrev Vec := ℝ × ℝ
def lin (p : Pt) (v : Vec) : ℝ := p.1 * v.1 + p.2 * v.2
def atom (v : Vec) (p : Pt) := exp (lin p v)
def half (v : Vec) (p : Pt) := exp (lin p v / 2)
def shape (t : Test) : Prop :=
  inside t.p ∧ inside t.r ∧
  2*t.d.1 = t.p.1+t.r.1 ∧ 2*t.d.2 = t.p.2+t.r.2 ∧
  2*t.e.1 = t.p.1-t.r.1 ∧ 2*t.e.2 = t.p.2-t.r.2

theorem geometry {s t} (h : valid s t) : shape t := by
  rcases h with ⟨u,v,_,_,_,a,b,c,d,_⟩
  exact ⟨u,v,a,b,c,d⟩

theorem linOpp (p : Pt) (v : Vec) : lin (opp p) v = -lin p v := by
  simp only [lin,opp,Int.cast_neg]; ring

theorem pairMul (v : Vec) (p : Pt) : half v p * half v (opp p) = 1 := by
  unfold half
  rw [linOpp, ← Real.exp_add, show lin p v / 2 + -lin p v / 2 = 0 by ring, Real.exp_zero]

theorem midpoint (v : Vec) (d p r : Pt) (a : 2*d.1 = p.1+r.1) (b : 2*d.2 = p.2+r.2) :
    atom v d = half v p * half v r := by
  have c : 2*(d.1 : ℝ) = p.1+(r.1 : ℝ) := by exact_mod_cast a
  have e : 2*(d.2 : ℝ) = p.2+(r.2 : ℝ) := by exact_mod_cast b
  unfold atom half
  rw [← Real.exp_add]
  congr 1
  unfold lin
  linarith [congrArg (fun z : ℝ => z*v.1) c, congrArg (fun z : ℝ => z*v.2) e]

structure Coef where
  a : ℝ
  b : ℝ
  c : ℝ
  d : ℝ

def den (q : Coef) := 2*(q.a*q.b+q.c*q.d)
def leftC (q : Coef) : Nat → ℝ
  | 0 | 4 | 5 | 8 | 9 => q.a
  | 2 => q.c
  | 3 => q.d
  | _ => q.b
def rightC (q : Coef) : Nat → ℝ
  | 0 => q.a
  | 1 => q.b
  | 2 | 6 | 7 | 8 | 9 => q.c
  | _ => q.d
def coeff (q : Coef) (i : Nat) := leftC q i * rightC q i / den q
def ok (q : Coef) := 0 ≤ q.a ∧ 0 ≤ q.b ∧ 0 ≤ q.c ∧ 0 ≤ q.d
def weightsR (_ : Test) (w : Nat → ℝ) := ∃ q, ok q ∧ 0 < den q ∧ w = coeff q

def evalSq (t : Test) (q : Coef) (v : Vec) :=
  q.a*half v t.p - q.b*half v (opp t.p) - q.c*half v t.r + q.d*half v (opp t.r)

theorem atomSquare (t : Test) (ht : shape t) (q : Coef) (hq : 0 < den q) (v : Vec) :
    weighted (coeff q) (endpoint (atom v) (atom v) t) 12 =
     1 + (evalSq t q v)^2 / den q := by
  obtain ⟨_,_,a,b,c,d⟩ := ht
  have f := midpoint v t.d t.p t.r a b
  have g := midpoint v (opp t.d) (opp t.p) (opp t.r) (by simp [opp];omega) (by simp [opp];omega)
  have h := midpoint v t.e t.p (opp t.r) (by simp [opp];omega) (by simp [opp];omega)
  have j := midpoint v (opp t.e) (opp t.p) t.r (by simp [opp];omega) (by simp [opp];omega)
  have sq (p : Pt) := midpoint v p p p (by omega) (by omega)
  simp only [weighted,total,endpoint,coeff,leftC,rightC,f,g,h,j,sq,evalSq]
  field_simp [hq.ne']
  unfold den
  nlinarith only [congrArg (fun x => 2*q.a*q.b*x) (pairMul v t.p),
    congrArg (fun x => 2*q.c*q.d*x) (pairMul v t.r)]

def shift (m h : Vec) : Vec := (m.1+h.1,m.2+h.2)
def refR (m h : Vec) (w : ℝ) (p : Pt) :=
  w * atom (shift m h) p + (1-w) * atom (shift m (-h)) p
def projR (h : Vec) (p : Pt) := half h p - half h (opp p)
def witness (m : Vec) (t : Test) (a b : ℝ) : Coef :=
  ⟨a*half m (opp t.p),a*half m t.p,b*half m (opp t.r),b*half m t.r⟩

theorem detW (m : Vec) (t : Test) (a b : ℝ) :
    den (witness m t a b) = 2*(a^2+b^2) := by
  simp only [den,witness]
  calc
    _ = 2*(a^2*(half m t.p*half m (opp t.p))+b^2*(half m t.r*half m (opp t.r))) := by ring
    _ = _ := by rw [pairMul,pairMul];ring

theorem translated (m h : Vec) (p : Pt) :
    half (shift m h) p = half m p * half h p := by
  unfold half lin shift
  rw [← Real.exp_add]
  congr 1
  ring

theorem shiftedEval (m h : Vec) (t : Test) (a b : ℝ) :
    evalSq t (witness m t a b) (shift m h) = a*projR h t.p - b*projR h t.r := by
  have f (p : Pt) := pairMul m p
  have l (p : Pt) (x : ℝ) : x * half m (opp p) * half (shift m h) p = x * half h p := by
    rw [translated,show x * half m (opp p) * (half m p * half h p) =
        (half m p * half m (opp p))*(x*half h p) by ring,f,one_mul]
  have r (p : Pt) (x : ℝ) : x * half m p * half (shift m h) (opp p) = x * half h (opp p) := by
    rw [translated,show x * half m p * (half m (opp p) * half h (opp p)) =
        (half m p * half m (opp p))*(x*half h (opp p)) by ring,f,one_mul]
  simp only [evalSq,witness,l,r,projR]
  ring

theorem projNeg (h : Vec) (p : Pt) : projR (-h) p = -projR h p := by
  have f : lin p (-h) = -lin p h := by simp [lin]; ring
  unfold projR half
  rw [linOpp,linOpp,f,neg_neg]
  ring

theorem combine (t : Test) (q : Nat → ℝ) (x y : Pt → ℝ) (w : ℝ) (n : Nat) :
    let f := fun p => w*x p + (1-w)*y p
    weighted q (endpoint f f t) n =
      w * weighted q (endpoint x x t) n + (1-w)*weighted q (endpoint y y t) n := by
  intro f
  have step (i : Nat) : endpoint f f t i =
      w * endpoint x x t i + (1-w)*endpoint y y t i := by
    unfold endpoint f
    split <;> ring
  unfold weighted
  induction n with
  | zero => simp [total]
  | succ n ih =>
    simp only [total]
    rw [ih,step n]
    ring

theorem refSquare (t : Test) (ht : shape t) (a b w : ℝ) (m h : Vec)
    (hp : 0 < den (witness m t a b)) :
    weighted (coeff (witness m t a b)) (endpoint (refR m h w) (refR m h w) t) 12 =
      1 + 1/den (witness m t a b) *
        ((a*projR h t.p + -(b*projR h t.r))*(a*projR h t.p + -(b*projR h t.r))) := by
  unfold refR
  rw [combine t _ (atom (shift m h)) (atom (shift m (-h))) w,
      atomSquare t ht _ hp, atomSquare t ht _ hp, shiftedEval, shiftedEval, projNeg,projNeg]
  ring

theorem bounds (K : ℝ) (m : Vec) (hm : |m.1| ≤ K ∧ |m.2| ≤ K)
    (p : Pt) (hp : inside p) :
    half m p ≤ exp (2*K) ∧ half m (opp p) ≤ exp (2*K) := by
  rcases hp with ⟨a,b,c,d,_⟩
  have h1 : |(p.1 : ℝ)| ≤ 2 := abs_le.mpr ⟨by exact_mod_cast a,by exact_mod_cast b⟩
  have h2 : |(p.2 : ℝ)| ≤ 2 := abs_le.mpr ⟨by exact_mod_cast c,by exact_mod_cast d⟩
  have h3 : |lin p m| ≤ 2*K+2*K := by
    unfold lin
    refine (abs_add_le _ _).trans (add_le_add ?_ ?_)
    · rw [abs_mul]; exact mul_le_mul h1 hm.1 (abs_nonneg _) (by norm_num)
    · rw [abs_mul]; exact mul_le_mul h2 hm.2 (abs_nonneg _) (by norm_num)
  unfold half
  rw [linOpp]
  constructor <;> apply Real.exp_le_exp.mpr <;> linarith [abs_le.mp h3]

theorem weightsPos (t : Test) (w : Nat → ℝ) (hw : weightsR t w) (i : Nat) :
    0 ≤ w i := by
  obtain ⟨q,⟨a,b,c,d⟩,h,rfl⟩ := hw
  apply div_nonneg _ h.le
  apply mul_nonneg
  · unfold leftC; split <;> assumption
  · unfold rightC; split <;> assumption

theorem witnessBounds (m : Vec) (t : Test) (ht : shape t) (a b K : ℝ)
    (hm : |m.1| ≤ K ∧ |m.2| ≤ K) (box : unitBox a b) :
    let q := witness m t a b
    ok q ∧ 2 ≤ den q ∧ ∀ i, coeff q i ≤ exp (4*K)/2 := by
  intro q
  obtain ⟨a0,a1,b0,b1,one⟩ := box
  have hn : 2 ≤ den q := by
    unfold q
    rw [detW]
    rcases one with e|e <;> rw [e] <;> nlinarith [sq_nonneg a,sq_nonneg b]
  have ho : ok q := by
    simp only [ok,q,witness,half]
    exact ⟨mul_nonneg a0 (exp_pos _).le,mul_nonneg a0 (exp_pos _).le,
      mul_nonneg b0 (exp_pos _).le,mul_nonneg b0 (exp_pos _).le⟩
  refine ⟨ho,hn,?_⟩
  intro i
  have qa : q.a ≤ exp (2*K) := (mul_le_of_le_one_left (exp_pos _).le a1).trans (bounds K m hm t.p ht.1).2
  have qb : q.b ≤ exp (2*K) := (mul_le_of_le_one_left (exp_pos _).le a1).trans (bounds K m hm t.p ht.1).1
  have qc : q.c ≤ exp (2*K) := (mul_le_of_le_one_left (exp_pos _).le b1).trans (bounds K m hm t.r ht.2.1).2
  have qd : q.d ≤ exp (2*K) := (mul_le_of_le_one_left (exp_pos _).le b1).trans (bounds K m hm t.r ht.2.1).1
  have l : leftC q i ≤ exp (2*K) := by unfold leftC;split <;> assumption
  have r : rightC q i ≤ exp (2*K) := by unfold rightC;split <;> assumption
  obtain ⟨ha,hb,hc,hd⟩ := ho
  have rn : 0 ≤ rightC q i := by unfold rightC;split <;> assumption
  have e := mul_le_mul l r rn (exp_pos _).le
  rw [← exp_add,show 2*K+2*K=4*K by ring] at e
  exact div_le_div₀ (exp_pos _).le e (by norm_num) hn

def testsR (t : Test) := shape t ∧ inside t.d ∧ inside t.e ∧ t.p.1 * t.r.2 ≠ t.r.1 * t.p.2

-- Oriented half-separation. The sector split is at 2*h.1 = h.2.
theorem oriented (h : Vec) (a0 : 0 ≤ h.1) (ab : h.1 ≤ h.2)
    (p : Pt) (u : 0 ≤ dot p (1,2))
    (v : 0 ≤ dot p (if decide (h.2 ≤ 2*h.1) then (1,1) else (0,1))) :
    0 ≤ projR h p := by
  have h1 : 0 ≤ (p.1 : ℝ) + 2*(p.2 : ℝ) := by
    have m : 0 ≤ p.1+2*p.2 := by simp [dot] at u;omega
    exact_mod_cast m
  have hn : 0 ≤ lin p h := by
    unfold lin
    by_cases d : h.2 ≤ 2*h.1
    · simp [d,dot] at v
      have h2 : 0 ≤ (p.1 : ℝ) + (p.2 : ℝ) := by exact_mod_cast v
      nlinarith only [mul_nonneg h1 (sub_nonneg.mpr ab),mul_nonneg h2 (sub_nonneg.mpr d)]
    · simp [d,dot] at v
      have h2 : 0 ≤ (p.2 : ℝ) := by exact_mod_cast v
      nlinarith only [mul_nonneg h1 a0,mul_nonneg h2 (sub_nonneg.mpr (le_of_not_ge d))]
  unfold projR half
  rw [linOpp]
  exact sub_nonneg.mpr (exp_le_exp.mpr (by linarith))

def realModel (K w : ℝ) (m h : Vec) (hm : |m.1| ≤ K ∧ |m.2| ≤ K)
    (a0 : 0 ≤ h.1) (ab : h.1 ≤ h.2) :
    Model ℝ (decide (h.2 ≤ 2*h.1)) testsR weightsR (refR m h w) 1 (exp (4*K)/2) where
  proj := projR h
  covers := by
    intro t ht
    exact ⟨geometry ht,ht.2.2.1,ht.2.2.2.1,ht.2.2.2.2.1⟩
  sign := oriented h a0 ab
  square := by
    intro t ht a b box
    obtain ⟨ho,hn,hb⟩ := witnessBounds m t (geometry ht) a b K hm box
    have hd : 0 < den (witness m t a b) := by linarith
    have hw : weightsR t (coeff (witness m t a b)) := ⟨_,ho,hd,rfl⟩
    exact ⟨_,_,hw,fun i _ => ⟨weightsPos _ _ hw i,hb i⟩,refSquare t (geometry ht) a b w m h hd⟩

def Passing (cap low : Pt → ℝ) (k : Nat) : Set ℝ :=
  {z | 0 ≤ z ∧ allowed testsR weightsR cap low z k}

theorem acceptedBound (K w δ z : ℝ) (m h : Vec)
    (hm : |m.1| ≤ K ∧ |m.2| ≤ K) (a0 : 0 ≤ h.1) (ab : h.1 ≤ h.2)
    (cap low : Pt → ℝ) (bad : List Pt) (k : Nat) (hb : bad.length ≤ k) (hk : k ≤ 3)
    (hd : 0 ≤ δ) (hu : ∀ p, cap p ≤ refR m h w p + δ)
    (hl : ∀ p, p ∉ bad → refR m h w p - δ ≤ low p) (hz : z ∈ Passing cap low k) :
    z ≤ 1 + 6*exp (4*K)*δ := by
  have b := linear realLaws _ _ _ cap low _ _ _ δ z (realModel K w m h hm a0 ab)
    bad k hb hk hd hu (fun p hp => by linarith [hl p hp]) hz.2
  apply le_trans b
  simp only [total]
  exact le_of_eq (by ring)

def exactR (M : Pt → ℝ) (c : ℝ) :=
  ∀ t, testsR t → ∀ w, weightsR t w → c ≤ weighted w (endpoint M M t) 12

theorem atomExact (v : Vec) : exactR (atom v) 1 := by
  intro t ht w hw
  obtain ⟨q,_,pos,rfl⟩ := hw
  rw [atomSquare t ht.1 _ pos]
  exact le_add_of_nonneg_right (div_nonneg (sq_nonneg _) pos.le)

inductive ConvexMix : (Pt → ℝ) → Prop
| point (v : Vec) : ConvexMix (atom v)
| mix {f g : Pt → ℝ} (w : ℝ) (hw : 0 ≤ w) (hu : w ≤ 1)
    (hf : ConvexMix f) (hg : ConvexMix g) : ConvexMix (fun p => w*f p + (1-w)*g p)

theorem mixExact {M} (hm : ConvexMix M) : exactR M 1 := by
  induction hm with
  | point v => exact atomExact v
  | @mix f g w hw hu _ _ ih ig =>
    intro t ht u hq
    rw [combine t u f g w]
    have eq : (1:ℝ) = w*1+(1-w)*1 := by ring
    exact eq.le.trans (add_le_add (mul_le_mul_of_nonneg_left (ih t ht u hq) hw)
        (mul_le_mul_of_nonneg_left (ig t ht u hq) (sub_nonneg.mpr hu)))


open Filter Topology
def OpticalLimit (M : Pt → ℝ) : Prop :=
  ∃ f : ℕ → Pt → ℝ, (∀ n, ConvexMix (f n)) ∧ ∀ p, Tendsto (fun n => f n p) atTop (𝓝 (M p))

theorem finiteLimit {M} (h : ConvexMix M) : OpticalLimit M :=
  ⟨fun _ => M, fun _ => h, fun _ => tendsto_const_nhds⟩

theorem limitExact {M} (h : OpticalLimit M) : exactR M 1 := by
  obtain ⟨f,hf,lim⟩ := h
  intro t ht w hw
  have site (i : ℕ) :
      Tendsto (fun n => endpoint (f n) (f n) t i) atTop (𝓝 (endpoint M M t i)) := by
    unfold endpoint
    split <;> first | exact lim _ | exact (lim _).neg
  have result (j : ℕ) : Tendsto (fun n => weighted w (endpoint (f n) (f n) t) j)
      atTop (𝓝 (weighted w (endpoint M M t) j)) := by
    unfold weighted
    induction j with
    | zero => exact tendsto_const_nhds
    | succ j ih =>
      simp only [total]
      exact ih.add (tendsto_const_nhds.mul (site j))
  exact ge_of_tendsto (result 12) (Eventually.of_forall (fun n => mixExact (hf n) t ht w hw))

theorem realStability (K w δ : ℝ) (m h : Vec)
    (hm : |m.1| ≤ K ∧ |m.2| ≤ K) (a0 : 0 ≤ h.1) (ab : h.1 ≤ h.2)
    (cap low M : Pt → ℝ) (bad : List Pt) (k : Nat) (hb : bad.length ≤ k) (hk : k ≤ 3)
    (hd : 0 ≤ δ) (hu : ∀ p, cap p ≤ refR m h w p + δ)
    (hl : ∀ p, p ∉ bad → refR m h w p - δ ≤ low p)
    (mix : OpticalLimit M) (up : ∀ p, M p ≤ cap p) (lo : ∀ p, p ∉ bad → low p ≤ M p)
    (upperOnly : ℝ) (safe : 1 ≤ upperOnly) :
    let B := min upperOnly (sSup (Passing cap low k))
    1 ≤ B ∧ B ≤ 1 + 6*exp (4*K)*δ := by
  have good : (1:ℝ) ∈ Passing cap low k :=
    ⟨zero_le_one,protection realLaws testsR weightsR cap low M 1 bad k hb up
      (fun p hp => neg_le_neg (lo p hp)) (fun t wt hw i _ => weightsPos t wt hw i) (limitExact mix)⟩
  have ub : ∀ z ∈ Passing cap low k, z ≤ 1 + 6*exp (4*K)*δ :=
    fun z => acceptedBound K w δ z m h hm a0 ab cap low bad k hb hk hd hu hl
  exact ⟨le_min safe (le_csSup ⟨_,ub⟩ good), (min_le_right _ _).trans (csSup_le ⟨1,good⟩ ub)⟩


-- Finite window versions. Values outside the punctured square are immaterial.
theorem oppIn {p : Pt} (h : inside p) : inside (opp p) := by
  rcases p with ⟨x,y⟩
  simp [inside,opp] at *
  omega

def pad (u outside : Pt → ℝ) (p : Pt) := if inside p then u p else outside p

theorem padPass (cap low f : Pt → ℝ) (k : ℕ) :
    Passing (pad cap f) (pad low f) k = Passing cap low k := by
  have eq (t : Test) (ht : testsR t) :
      endpoint (pad cap f) (pad low f) t = endpoint cap low t := by
    obtain ⟨⟨a,b,_⟩,d,e,_⟩ := ht
    funext i
    unfold endpoint
    split <;> simp [pad,a,b,d,e,oppIn a,oppIn b,oppIn d,oppIn e]
  ext z
  simp only [Passing,Set.mem_setOf_eq,allowed]
  constructor
  · rintro ⟨hz,l,hl,h⟩
    refine ⟨hz,l,hl,?_⟩
    intro t ht hkeep u hu
    rw [← eq t ht]
    exact h t ht hkeep u hu
  · rintro ⟨hz,l,hl,h⟩
    refine ⟨hz,l,hl,?_⟩
    intro t ht hkeep u hu
    rw [eq t ht]
    exact h t ht hkeep u hu

def feasibleCaps (cap : Pt → ℝ) : Set ℝ :=
  {z | 0 ≤ z ∧ ∃ M, OpticalLimit M ∧ ∀ p, inside p → z * M p ≤ cap p}

theorem axialPair {M} (h : ConvexMix M) (p : Pt) : 2 ≤ M p + M (opp p) := by
  induction h with
  | point v =>
    unfold atom
    rw [linOpp]
    linarith [Real.add_one_le_exp (lin p v),Real.add_one_le_exp (-lin p v)]
  | @mix f g w hw hu _ _ ih ig =>
    calc
      (2:ℝ) = w*2 + (1-w)*2 := by ring
      _ ≤ w*(f p + f (opp p)) + (1-w)*(g p + g (opp p)) :=
        add_le_add (mul_le_mul_of_nonneg_left ih hw) (mul_le_mul_of_nonneg_left ig (sub_nonneg.mpr hu))
      _ = _ := by ring

theorem capBound (cap : Pt → ℝ) : BddAbove (feasibleCaps cap) := by
  let p : Pt := (1,0)
  have hp : inside p := by decide
  refine ⟨(cap p + cap (opp p))/2,?_⟩
  rintro z ⟨hz,M,⟨f,hf,lim⟩,hu⟩
  have aux : 2 ≤ M p + M (opp p) :=
    ge_of_tendsto ((lim p).add (lim (opp p))) (Eventually.of_forall fun n => axialPair (hf n) p)
  linarith [mul_le_mul_of_nonneg_left aux hz,hu p hp,hu (opp p) (oppIn hp)]

def ceiling (cap low : Pt → ℝ) (k : ℕ) :=
  min (sSup (feasibleCaps cap)) (sSup (Passing cap low k))

theorem windowStability (K w δ : ℝ) (m h : Vec)
    (hm : |m.1| ≤ K ∧ |m.2| ≤ K) (a0 : 0 ≤ h.1) (ab : h.1 ≤ h.2)
    (cap low M : Pt → ℝ) (bad : List Pt) (k : Nat) (hb : bad.length ≤ k) (hk : k ≤ 3)
    (hd : 0 ≤ δ) (hu : ∀ p, inside p → cap p ≤ refR m h w p + δ)
    (hl : ∀ p, inside p → p ∉ bad → refR m h w p - δ ≤ low p)
    (mix : OpticalLimit M) (up : ∀ p, inside p → M p ≤ cap p)
    (lo : ∀ p, inside p → p ∉ bad → low p ≤ M p) :
    1 ≤ ceiling cap low k ∧ ceiling cap low k ≤ 1 + 6*exp (4*K)*δ := by
  have good : (1:ℝ) ∈ Passing cap low k := by
    rw [← padPass cap low M]
    refine ⟨zero_le_one,protection realLaws testsR weightsR _ _ M 1 bad k hb ?_ ?_
      (fun t wt hw i _ => weightsPos t wt hw i) (limitExact mix)⟩
    · intro p; unfold pad; split
      · exact up p (by assumption)
      · exact le_rfl
    · intro p hp; apply neg_le_neg; unfold pad; split
      · exact lo p (by assumption) hp
      · exact le_rfl
  have safe : (1:ℝ) ∈ feasibleCaps cap :=
    ⟨zero_le_one,M,mix,fun p hp => by simpa using up p hp⟩
  have ub : ∀ z ∈ Passing cap low k, z ≤ 1 + 6*exp (4*K)*δ := by
    intro z hz
    rw [← padPass cap low (refR m h w)] at hz
    refine acceptedBound K w δ z m h hm a0 ab _ _ bad k hb hk hd ?_ ?_ hz
    · intro p;unfold pad;split
      · exact hu p (by assumption)
      · linarith
    · intro p hp;unfold pad;split
      · exact hl p (by assumption) hp
      · linarith
  exact ⟨le_min (le_csSup (capBound cap) safe) (le_csSup ⟨_,ub⟩ good),
    (min_le_right _ _).trans (csSup_le ⟨1,good⟩ ub)⟩

#print axioms windowStability

theorem scaleEndpoint (t : Test) (w : Nat → ℝ) (c : ℝ) (f : Pt → ℝ) (n : ℕ) :
    weighted w (endpoint (fun p => c * f p) (fun p => c * f p) t) n =
      c * weighted w (endpoint f f t) n := by
  have step (i : ℕ) : endpoint (fun p => c * f p) (fun p => c * f p) t i =
      c * endpoint f f t i := by
    unfold endpoint
    split <;> ring
  unfold weighted
  induction n with
  | zero => simp [total]
  | succ n ih =>
    simp only [total]
    rw [ih, step n]
    ring

-- The coincident zero-slope example witnesses order delta on the same window.
theorem linearAttained (δ : ℝ) (hd : 0 ≤ δ) (k : ℕ) (hk : k ≤ 3) :
    1 + δ ≤ ceiling (fun _ => 1+δ) (fun _ => 1) k := by
  let u : Pt → ℝ := fun _ => 1+δ
  let l : Pt → ℝ := fun _ => 1
  let v : Vec := (0,0)
  have h0 (p : Pt) : atom v p = 1 := by simp [atom,lin,v]
  have nr (p : Pt) : refR v v 1 p = 1 := by simp [refR,atom,lin,shift,v]
  have nh : 0 ≤ 1+δ := by linarith
  have admissible : (1+δ) ∈ feasibleCaps u :=
    ⟨nh,atom v,finiteLimit (.point v),fun p _ => by simp [u,h0]⟩
  have feasible : (1+δ) ∈ Passing u l k := by
    refine ⟨nh,protection realLaws testsR weightsR u l (fun p => (1+δ)*atom v p)
        (1+δ) [] k (by simp) ?_ ?_ (fun t wt hw i _ => weightsPos t wt hw i) ?_⟩
    · intro p; simp [h0,u]
    · intro p _
      simp only [h0,mul_one,l]; linarith
    · intro t ht wt hw
      rw [scaleEndpoint]
      simpa using mul_le_mul_of_nonneg_left (atomExact v t ht wt hw) nh
  have bdd : BddAbove (Passing u l k) := by
    refine ⟨1+6*exp (4*0)*δ,?_⟩
    intro z hz
    refine acceptedBound 0 1 δ z v v (by simp [v]) (by simp [v]) (by simp [v])
      u l [] k (by simp) hk hd ?_ ?_ hz
    · intro p;rw [nr]
    · intro p _;rw [nr];unfold l;linarith
  exact le_min (le_csSup (capBound u) admissible) (le_csSup bdd feasible)

#print axioms linearAttained

#print axioms realStability
end
end Optical
