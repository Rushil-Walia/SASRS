# SASRS — Tennis Rules Reference

Official ITF (International Tennis Federation) rules implemented in the SASRS rule engine.

---

## Court Dimensions (ITF Standard)

| Measurement | Value |
|-------------|-------|
| Full court length | 23.77 m (78 ft) |
| Doubles width | 10.97 m (36 ft) |
| Singles width | 8.23 m (27 ft) |
| Doubles alley width | 1.37 m (4.5 ft) |
| Net to service line | 6.40 m (21 ft) |
| Net to baseline | 11.885 m (39 ft) |
| Net height (center) | 0.914 m (3 ft) |
| Net height (posts) | 1.07 m (3.5 ft) |
| Ball diameter | ~6.7 cm |

---

## ITF Rule: Ball IN/OUT

> **ITF Rules of Tennis, Rule 24:**
> A ball is "in" if any part of the ball touches the line.

### SASRS Implementation

The boundary rule uses a **contact radius** model:

```
contact_radius = ball_radius (3.35cm) + detection_uncertainty + safety_margin
```

- If ball center + contact_radius is fully **inside** the boundary → **CLEARLY_IN**
- If the ball contact area **overlaps a line** → **ON_LINE** → **IN** (per ITF rules)
- If ball center + contact_radius is fully **outside** the boundary → **CLEARLY_OUT**
- If uncertainty prevents a definitive call → **UNCERTAIN** → flagged for human review

### Decision Mapping

| Classification | Decision | Auto-Issuing |
|---------------|----------|:-----:|
| CLEARLY_IN | IN | ✅ (if HIGH confidence) |
| ON_LINE | IN | ✅ (if HIGH confidence) |
| CLEARLY_OUT | OUT | ✅ (if HIGH confidence) |
| UNCERTAIN | UNCERTAIN | ❌ (always flagged) |

---

## Service Box Rules

> **ITF Rules of Tennis, Rule 18:**
> The server must stand behind the baseline and serve diagonally into the
> opponent's service box.

### Service Boxes

```
         ┌─────────┬─────────┐
         │  DEUCE  │   AD    │  ← Far side service boxes
         │  (FAR)  │  (FAR)  │    (Player 1 targets these)
         ├─────────┴─────────┤ ← Net
         │   AD    │  DEUCE  │  ← Near side service boxes
         │  (NEAR) │  (NEAR) │    (Player 2 targets these)
         └─────────┴─────────┘
```

- Player 1 (near side) serves to **far side** service boxes
- Player 2 (far side) serves to **near side** service boxes
- **Deuce** side: right side when facing the net
- **Ad** side: left side when facing the net

### Decision Mapping

| Serve Landing | Decision |
|---------------|----------|
| Inside correct service box | IN |
| On the line of service box | IN |
| Outside service box | FAULT |
| Uncertain | UNCERTAIN |

---

## Bounce Detection

A bounce is detected by analyzing the ball's vertical velocity trajectory:

1. Ball descending (vy > 0, in image coordinates)
2. Sign change in vertical velocity
3. Ball ascending (vy < 0)
4. Sustained direction change for N frames

### Confidence Levels

| Level | Sustained Frames | Confidence |
|-------|------------------|:-----:|
| CONFIRMED | ≥ 5 | 90% |
| PROBABLE | ≥ 3 | 70% |
| UNCERTAIN | < 3 | 40% |
