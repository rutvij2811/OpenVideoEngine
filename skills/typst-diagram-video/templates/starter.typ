// Sprint 11 canary benchmark: Typst (Rust typesetting + vector engine)
// Exact 1080x1920 via 1080pt x 1920pt at --ppi 72 (1pt = 1px).
// Parameterized per frame via --input t=<seconds> and --input frame=<0..299>.

#let t = float(sys.inputs.at("t", default: "0.5"))
#let frame = int(sys.inputs.at("frame", default: "15"))

#let clamp01(x) = calc.max(0.0, calc.min(1.0, x))
#let lerp(a, b, k) = a + (b - a) * k
#let ease-out-cubic(x) = 1.0 - calc.pow(1.0 - clamp01(x), 3)
#let ease-in-out-cubic(x) = {
  let k = clamp01(x)
  if k < 0.5 { 4.0 * k * k * k } else { 1.0 - calc.pow(-2.0 * k + 2.0, 3) / 2.0 }
}
#let ease-out-back(x, s: 1.55) = {
  let k = clamp01(x) - 1.0
  1.0 + (s + 1.0) * k * k * k + s * k * k
}
#let ease-out-spring(x) = {
  let k = clamp01(x)
  if k == 0.0 or k == 1.0 { k } else { 1.0 - calc.exp(-7.5 * k) * calc.cos(11.0 * k) }
}

#let cyan = rgb("#38bdf8")
#let violet = rgb("#a78bfa")
#let green = rgb("#34d399")
#let slate-bg = rgb("#0f172a")
#let muted = rgb("#94a3b8")
#let dim = rgb("#64748b")
#let white-soft = rgb("#f8fafc")

#let fmt-num(n) = {
  let s = str(n)
  if s.len() > 3 {
    s.slice(0, s.len() - 3) + "," + s.slice(s.len() - 3)
  } else { s }
}

#let fmt-time(sec) = {
  let whole = calc.floor(sec)
  let frac = calc.floor((sec - whole) * 100.0 + 0.5)
  let fstr = if frac < 10 { "0" + str(frac) } else { str(frac) }
  str(whole) + "." + fstr + "s"
}

#let pad3(n) = {
  if n < 10 { "00" + str(n) }
  else if n < 100 { "0" + str(n) }
  else { str(n) }
}

#let render-frame(t, frame) = [
#let rng(a, b) = clamp01((t - a) / (b - a))
#let beat = if t < 2.0 { 1 } else if t < 4.5 { 2 } else if t < 7.5 { 3 } else { 4 }

#set page(
  width: 1080pt,
  height: 1920pt,
  margin: 0pt,
  fill: gradient.linear(
    rgb("#0b1120"),
    rgb("#0d1117"),
    rgb("#11162a"),
    angle: 160deg,
  ),
)
#set text(font: "Inter", fill: white-soft)

// ---------- Ambient Orbs & Grid ----------
#place(left + top, dx: -140pt, dy: 160pt,
  circle(radius: 300pt, fill: gradient.radial(
    rgb(56, 189, 248, 52), rgb(56, 189, 248, 0),
  ))
)
#place(right + bottom, dx: 150pt, dy: -220pt,
  circle(radius: 320pt, fill: gradient.radial(
    rgb(167, 139, 250, 56), rgb(167, 139, 250, 0),
  ))
)
#for gx in range(0, 13) {
  place(left + top, dx: (gx * 90) * 1pt, dy: 0pt,
    rect(width: 1pt, height: 1920pt, fill: rgb(148, 163, 184, 16))
  )
}
#for gy in range(0, 22) {
  place(left + top, dx: 0pt, dy: (gy * 90) * 1pt,
    rect(width: 1080pt, height: 1pt, fill: rgb(148, 163, 184, 16))
  )
}

// Deterministic floating particles
#for i in range(0, 20) {
  let seed-x = calc.rem(i * 197 + 73, 980) + 50
  let seed-y = calc.rem(i * 313 + 129, 1920)
  let spd = 22.0 + calc.rem(i * 17, 42)
  let ph = i * 0.85
  let px = seed-x + calc.sin(t * 0.9 + ph) * 24.0
  let py = calc.rem(seed-y - t * spd + 7680.0, 1920.0)
  let r = (2.5 + calc.rem(i * 7, 4)) * 1pt
  let col = if calc.rem(i, 3) == 0 { cyan } else if calc.rem(i, 3) == 1 { violet } else { green }
  let alpha = int(42 + 32 * calc.sin(t * 2.2 + ph))
  place(left + top, dx: px * 1pt, dy: py * 1pt,
    circle(radius: r, fill: col.transparentize(100% - alpha * 1%))
  )
}

// ---------- Masthead & Footer ----------
#place(left + top, dx: 90pt, dy: 118pt,
  box(width: 900pt)[
    #grid(
      columns: (1fr, auto),
      align: (left + horizon, right + horizon),
      [
        #box(baseline: 0pt, circle(radius: 7pt, fill: green))
        #h(14pt)
        #text(font: "Cascadia Mono", size: 24pt, fill: muted)[CANARY v1 · 9:16]
      ],
      [
        #box(
          inset: (x: 20pt, y: 10pt),
          radius: 999pt,
          fill: rgb(15, 23, 42, 215),
          stroke: 2pt + rgb(56, 189, 248, 125),
        )[
          #text(font: "Cascadia Mono", size: 22pt, fill: cyan)[BEAT #beat/4 · #fmt-time(t)]
        ]
      ],
    )
  ]
)

#let prog = frame / 299.0
#place(left + bottom, dx: 90pt, dy: -180pt,
  box(width: 900pt)[
    #box(width: 900pt, height: 8pt, radius: 999pt, fill: rgb(148, 163, 184, 48))[
      #box(
        width: calc.max(8.0, 900.0 * prog) * 1pt,
        height: 8pt,
        radius: 999pt,
        fill: gradient.linear(cyan, violet, green),
      )
    ]
    #v(14pt)
    #grid(
      columns: (1fr, 1fr),
      align: (left, right),
      text(font: "Cascadia Mono", size: 22pt, fill: dim)[typst-cetz-kino],
      text(font: "Cascadia Mono", size: 22pt, fill: dim)[FRAME #pad3(frame + 1) / 300],
    )
  ]
)

// ========== BEAT 1: TITLE HOOK (0.0 - 2.0s) ==========
#if t < 2.10 {
  let out = 1.0 - ease-in-out-cubic(rng(1.82, 2.08))
  let w1 = ease-out-spring(rng(0.0, 0.65))
  let w2 = ease-out-spring(rng(0.18, 0.85))
  let ul = ease-out-cubic(rng(0.35, 0.95))
  let badge = ease-out-cubic(rng(0.22, 0.72))

  let op1 = int(clamp01(out * w1 * 1.4) * 255)
  let op2 = int(clamp01(out * w2 * 1.4) * 255)
  let opb = int(clamp01(out * badge) * 255)

  place(center + horizon, dy: -10pt)[
    #stack(
      dir: ttb,
      spacing: 12pt,
      align(center,
        text(font: "Cascadia Mono", size: 26pt, tracking: 4pt, fill: rgb(56, 189, 248, opb))[
          SPRINT 11 · RUST TYPESET VECTOR
        ]
      ),
      v(14pt),
      align(center,
        move(dy: lerp(55.0, 0.0, w1) * 1pt,
          text(size: 136pt, weight: "bold", fill: rgb(248, 250, 252, op1))[VIDEO]
        )
      ),
      align(center,
        move(dy: lerp(55.0, 0.0, w2) * 1pt,
          text(size: 136pt, weight: "bold", fill: rgb(56, 189, 248, op2))[ENGINE]
        )
      ),
      v(18pt),
      align(center,
        box(width: 580pt, height: 12pt, radius: 999pt, fill: rgb(148, 163, 184, int(out * 52)))[
          #box(
            width: calc.max(1.0, 580.0 * ul) * 1pt,
            height: 12pt,
            radius: 999pt,
            fill: gradient.linear(cyan, violet, green),
          )
        ]
      ),
      v(28pt),
      align(center,
        box(
          inset: (x: 34pt, y: 18pt),
          radius: 18pt,
          fill: rgb(15, 23, 42, int(opb * 0.88)),
          stroke: 2pt + rgb(167, 139, 250, int(opb * 0.55)),
        )[
          #text(font: "Cascadia Mono", size: 26pt, fill: rgb(226, 232, 240, opb))[
            typst-cetz-kino · Pure Vector CLI
          ]
        ]
      ),
    )
  ]
}

// ========== BEAT 2: CHARACTER / RIG (2.0 - 4.5s) ==========
#if t >= 1.98 and t < 4.56 {
  let lt = t - 2.0
  let op = calc.min(ease-out-cubic(rng(2.0, 2.45)), 1.0 - ease-in-out-cubic(rng(4.25, 4.55)))
  let opa = int(op * 255)
  let enter-x = lerp(-260.0, 0.0, ease-out-back(rng(2.0, 2.55), s: 1.25))
  let breath = calc.sin(lt * 3.4) * 5.0
  let wave-deg = (52.0 + calc.sin(lt * 8.5) * 24.0) * 1deg
  let fore-deg = (-14.0 + calc.sin(lt * 8.5 - 0.55) * 26.0) * 1deg
  let head-deg = (calc.sin(lt * 2.2) * 3.5) * 1deg
  let blink = (lt > 0.7 and lt < 0.84) or (lt > 1.85 and lt < 1.98)
  let eye-h = if blink { 3.5pt } else { 19pt }

  place(center + top, dy: 430pt,
    stack(
      dir: ttb,
      spacing: 14pt,
      align(center, text(font: "Cascadia Mono", size: 26pt, tracking: 3pt, fill: rgb(167, 139, 250, opa))[
        TYPST VECTOR PIVOT RIG
      ]),
      align(center, text(size: 64pt, weight: "bold", fill: rgb(248, 250, 252, opa))[
        Pivot-Driven Wave
      ]),
    )
  )

  // Character canvas box (520x580)
  place(center + top, dx: enter-x * 1pt, dy: 635pt,
    box(width: 520pt, height: 580pt)[
      // Ground shadow
      #place(left + top, dx: 142pt, dy: 524pt,
        ellipse(width: (236.0 + breath * 2.8) * 1pt, height: 36pt, fill: rgb(0, 0, 0, int(op * 115)))
      )
      // Legs & shoes
      #place(left + top, dx: 210pt, dy: (395.0 + breath) * 1pt,
        rect(width: 38pt, height: 128pt, radius: 19pt, fill: rgb("#1e293b"), stroke: 4pt + cyan)
      )
      #place(left + top, dx: 272pt, dy: (395.0 + breath) * 1pt,
        rect(width: 38pt, height: 128pt, radius: 19pt, fill: rgb("#1e293b"), stroke: 4pt + cyan)
      )
      #place(left + top, dx: 194pt, dy: (505.0 + breath) * 1pt,
        rect(width: 60pt, height: 28pt, radius: 14pt, fill: cyan)
      )
      #place(left + top, dx: 266pt, dy: (505.0 + breath) * 1pt,
        rect(width: 60pt, height: 28pt, radius: 14pt, fill: cyan)
      )
      // Left resting arm
      #place(left + top, dx: 146pt, dy: (256.0 + breath) * 1pt,
        rotate((10.0 + calc.sin(lt * 3.4) * 4.0) * 1deg, origin: top + center,
          stack(
            rect(width: 36pt, height: 122pt, radius: 18pt, fill: rgb("#334155"), stroke: 3pt + rgb("#64748b")),
            move(dy: -16pt, align(center, circle(radius: 20pt, fill: white-soft))),
          )
        )
      )
      // Torso
      #place(left + top, dx: 182pt, dy: (238.0 + breath) * 1pt,
        rect(width: 156pt, height: 176pt, radius: 44pt, fill: slate-bg, stroke: 5pt + violet)
      )
      #place(left + top, dx: 220pt, dy: (286.0 + breath) * 1pt,
        rect(width: 80pt, height: 44pt, radius: 14pt, fill: rgb(56, 189, 248, 48), stroke: 3pt + cyan)[
          #align(center + horizon, circle(radius: 9pt, fill: green))
        ]
      )
      // Right waving arm: shoulder -> forearm -> hand pivot
      #place(left + top, dx: 316pt, dy: (156.0 + breath) * 1pt,
        rotate(wave-deg, origin: bottom + center,
          box(width: 36pt, height: 124pt)[
            #rect(width: 36pt, height: 124pt, radius: 18pt, fill: rgb("#334155"), stroke: 4pt + cyan)
            #place(center + bottom, dy: 2pt, circle(radius: 14pt, fill: cyan))
            #place(center + top, dy: -94pt,
              rotate(fore-deg, origin: bottom + center,
                box(width: 32pt, height: 106pt)[
                  #rect(width: 32pt, height: 106pt, radius: 16pt, fill: rgb("#334155"), stroke: 4pt + violet)
                  #place(center + top, dy: -28pt,
                    circle(radius: 24pt, fill: white-soft, stroke: 3pt + cyan)
                  )
                ]
              )
            )
          ]
        )
      )
      // Head
      #place(left + top, dx: 182pt, dy: (78.0 + breath) * 1pt,
        rotate(head-deg, origin: center + horizon,
          box(width: 156pt, height: 138pt)[
            #place(center + top, dy: -36pt, rect(width: 6pt, height: 38pt, radius: 3pt, fill: cyan))
            #place(center + top, dy: -49pt, circle(radius: 11pt, fill: green))
            #rect(width: 156pt, height: 138pt, radius: 46pt, fill: slate-bg, stroke: 6pt + cyan)
            #place(center + top, dy: 40pt,
              rect(width: 112pt, height: 58pt, radius: 22pt, fill: rgb("#020617"), stroke: 3pt + rgb("#334155"))[
                #place(left + horizon, dx: 20pt, rect(width: 18pt, height: eye-h, radius: 9pt, fill: cyan))
                #place(right + horizon, dx: -20pt, rect(width: 18pt, height: eye-h, radius: 9pt, fill: cyan))
              ]
            )
            #place(center + bottom, dy: -24pt, rect(width: 40pt, height: 6pt, radius: 3pt, fill: green))
          ]
        )
      )
    ]
  )

  let cap-op = int(ease-out-cubic(rng(2.30, 2.75)) * op * 255)
  place(center + top, dy: 1260pt,
    box(
      inset: (x: 36pt, y: 18pt),
      radius: 20pt,
      fill: rgb(15, 23, 42, int(cap-op * 0.92)),
      stroke: 2pt + rgb(52, 211, 153, int(cap-op * 0.52)),
    )[
      #text(size: 31pt, weight: "semibold", fill: rgb(248, 250, 252, cap-op))[
        Shoulder → Elbow → Hand · Breath & Blink
      ]
    ]
  )
}

// ========== BEAT 3: DIAGRAM & DATA (4.5 - 7.5s) ==========
#if t >= 4.48 and t < 7.56 {
  let op = calc.min(ease-out-cubic(rng(4.5, 4.82)), 1.0 - ease-in-out-cubic(rng(7.22, 7.55)))
  let opa = int(op * 255)
  let s1 = calc.max(0.05, ease-out-back(rng(4.50, 4.92)))
  let s2 = calc.max(0.05, ease-out-back(rng(4.68, 5.10)))
  let s3 = calc.max(0.05, ease-out-back(rng(4.86, 5.28)))
  let e1 = ease-in-out-cubic(rng(5.10, 5.65))
  let e2 = ease-in-out-cubic(rng(5.45, 6.00))
  let lbl-a = int(ease-out-cubic(rng(5.55, 6.05)) * opa)

  place(center + top, dy: 470pt,
    stack(
      dir: ttb,
      spacing: 14pt,
      align(center, text(font: "Cascadia Mono", size: 26pt, tracking: 3pt, fill: rgb(52, 211, 153, opa))[
        PUBLICATION-GRADE VECTOR + MATH
      ]),
      align(center, text(size: 64pt, weight: "bold", fill: rgb(248, 250, 252, opa))[
        Nodes → Edges → Flow
      ]),
    )
  )

  // Pipeline edges & nodes
  place(left + top, dx: 90pt, dy: 720pt,
    box(width: 900pt, height: 180pt)[
      // Track guides
      #place(left + horizon, dx: 214pt, rect(width: 129pt, height: 6pt, radius: 3pt, fill: rgb(148, 163, 184, 56)))
      #place(left + horizon, dx: 557pt, rect(width: 129pt, height: 6pt, radius: 3pt, fill: rgb(148, 163, 184, 56)))
      // Drawn edges
      #if e1 > 0.01 {
        place(left + horizon, dx: 214pt, rect(width: (129.0 * e1) * 1pt, height: 7pt, radius: 3.5pt, fill: cyan))
      }
      #if e2 > 0.01 {
        place(left + horizon, dx: 557pt, rect(width: (129.0 * e2) * 1pt, height: 7pt, radius: 3.5pt, fill: violet))
      }
      // Traveling packet dot
      #if t >= 5.35 {
        let cyc = calc.rem((t - 5.35) * 1.1, 2.0)
        let dx = if cyc < 1.0 { lerp(214.0, 343.0, ease-in-out-cubic(cyc)) } else { lerp(557.0, 686.0, ease-in-out-cubic(cyc - 1.0)) }
        place(left + horizon, dx: (dx - 12.0) * 1pt, circle(radius: 12pt, fill: white-soft, stroke: 4pt + cyan))
      }
      // 3 node cards
      #for (cx, lbl, sub, col, sc) in (
        (0pt, "INPUT", "Typst DSL", cyan, s1),
        (343pt, "TYPST", "Rust Core", violet, s2),
        (686pt, "MP4", "H.264 30fps", green, s3),
      ) {
        place(left + horizon, dx: cx,
          scale(sc * 100%,
            rect(width: 214pt, height: 156pt, radius: 28pt, fill: rgb("#111827"), stroke: 5pt + col)[
              #align(center + horizon)[
                #stack(
                  dir: ttb, spacing: 8pt,
                  text(size: 32pt, weight: "bold", fill: rgb(248, 250, 252, opa))[#lbl],
                  text(font: "Cascadia Mono", size: 18pt, fill: rgb(148, 163, 184, lbl-a))[#sub],
                )
              ]
            ]
          )
        )
      }
    ]
  )

  // Metric card + 3 staggered bars + live Typst equation badge!
  let cnt = int(calc.round(1280.0 * ease-out-cubic(rng(4.85, 6.65))))
  let b1 = calc.max(6.0, 112.0 * ease-out-back(rng(5.15, 5.85), s: 1.15))
  let b2 = calc.max(6.0, 150.0 * ease-out-back(rng(5.30, 6.00), s: 1.15))
  let b3 = calc.max(6.0, 184.0 * ease-out-back(rng(5.45, 6.15), s: 1.15))

  place(left + top, dx: 90pt, dy: 980pt,
    rect(width: 900pt, height: 270pt, radius: 28pt, fill: rgb(15, 23, 42, 228), stroke: 2pt + rgb(56, 189, 248, 102), inset: 38pt)[
      #grid(
        columns: (1fr, auto),
        align: (left + horizon, right + bottom),
        stack(
          dir: ttb, spacing: 14pt,
          text(font: "Cascadia Mono", size: 24pt, fill: muted)[TARGET BENCHMARK],
          text(size: 92pt, weight: "bold", fill: cyan)[#fmt-num(cnt)],
          text(size: 28pt, fill: rgb("#cbd5e1"))[frames · $f(t) = 1280 dot e(t)$],
        ),
        stack(
          dir: ltr, spacing: 22pt,
          align(bottom, rect(width: 54pt, height: b1 * 1pt, radius: (top: 12pt, bottom: 4pt), fill: gradient.linear(cyan, rgb("#0284c7"), angle: 90deg))),
          align(bottom, rect(width: 54pt, height: b2 * 1pt, radius: (top: 12pt, bottom: 4pt), fill: gradient.linear(violet, rgb("#7c3aed"), angle: 90deg))),
          align(bottom, rect(width: 54pt, height: b3 * 1pt, radius: (top: 12pt, bottom: 4pt), fill: gradient.linear(green, rgb("#059669"), angle: 90deg))),
        ),
      )
    ]
  )
}

// ========== BEAT 4: DEPTH & END CARD (7.5 - 10.0s) ==========
#if t >= 7.48 {
  let b4-in = ease-out-spring(rng(7.5, 8.35))
  let fade = if t < 9.55 { 1.0 } else { 1.0 - ease-in-out-cubic(rng(9.55, 9.98)) }
  let op = clamp01(rng(7.5, 7.82)) * fade
  let opa = int(op * 255)
  let lift = lerp(120.0, 0.0, b4-in)
  let sc = lerp(0.86, 1.0, b4-in)

  place(center + horizon, dy: lift * 1pt,
    scale(sc * 100%,
      box(width: 820pt, height: 560pt)[
        #place(center + horizon, dx: 36pt, dy: 42pt,
          rotate(3deg, rect(width: 820pt, height: 560pt, radius: 40pt, fill: rgb(30, 27, 75, int(op * 170)), stroke: 2pt + rgb(167, 139, 250, int(op * 105))))
        )
        #place(center + horizon, dx: 18pt, dy: 21pt,
          rotate(1.5deg, rect(width: 820pt, height: 560pt, radius: 40pt, fill: rgb(15, 23, 42, int(op * 218)), stroke: 2pt + rgb(56, 189, 248, int(op * 118))))
        )
        #rect(
          width: 820pt, height: 560pt, radius: 40pt,
          fill: gradient.linear(rgb(17, 28, 51, opa), rgb(11, 18, 32, opa), angle: 145deg),
          stroke: 3pt + rgb(56, 189, 248, opa),
        )[
          #align(center + horizon)[
            #stack(
              dir: ttb, spacing: 20pt,
              text(font: "Cascadia Mono", size: 26pt, tracking: 4pt, fill: rgb(52, 211, 153, opa))[BENCHMARK READY],
              text(size: 84pt, weight: "bold", fill: rgb(248, 250, 252, opa))[Typst],
              text(size: 32pt, fill: rgb(148, 163, 184, opa))[Rust Typesetting & Native Math Engine],
              box(
                inset: (x: 28pt, y: 14pt), radius: 999pt,
                fill: rgb(56, 189, 248, int(op * 42)), stroke: 2pt + rgb(56, 189, 248, opa),
              )[
                #text(font: "Cascadia Mono", size: 24pt, fill: rgb(56, 189, 248, opa))[typst CLI · Apache-2.0]
              ],
              text(font: "Cascadia Mono", size: 22pt, fill: rgb(100, 116, 139, opa))[Native Equations · Zero LaTeX · Parallel Frames],
            )
          ]
        ]
      ]
    )
  )
}
]

// Single-process batch mode: renders all 300 frames in ONE typst compile call!
#if sys.inputs.at("mode", default: "single") == "batch" {
  let fps = 30.0
  for f in range(0, 300) {
    render-frame(f / fps, f)
    if f < 299 { pagebreak() }
  }
} else {
  render-frame(t, frame)
}
