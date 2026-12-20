import {
  Circle,
  Layout,
  Line,
  Node,
  Rect,
  Txt,
  makeScene2D,
} from "@motion-canvas/2d";
import {
  all,
  chain,
  createRef,
  createSignal,
  delay,
  easeInOutCubic,
  easeOutBack,
  easeOutCubic,
  linear,
  tween,
  Vector2,
  waitFor,
} from "@motion-canvas/core";

const W = 1080;
const H = 1920;

// Deterministic PRNG (Mulberry32) for floating ambient particles
function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const rng = mulberry32(20261219);
const PARTICLES = Array.from({ length: 22 }, (_, i) => ({
  x: (rng() - 0.5) * W,
  y: (rng() - 0.5) * H,
  r: 3 + rng() * 5,
  speed: 18 + rng() * 42,
  phase: rng() * Math.PI * 2,
  color: i % 3 === 0 ? "#38bdf8" : i % 3 === 1 ? "#a78bfa" : "#34d399",
}));

export default makeScene2D(function* (view) {
  view.fill("#0b1120");

  // Shared reactive timeline clock (seconds 0..10)
  const time = createSignal(0);

  // Ambient glow orbs
  view.add(
    <Node>
      <Circle
        x={-370}
        y={-470}
        size={620}
        fill="rgba(56,189,248,0.12)"
      />
      <Circle
        x={390}
        y={420}
        size={660}
        fill="rgba(167,139,250,0.13)"
      />
    </Node>,
  );

  // Subtle grid lines
  const gridNode = <Node />;
  for (let gx = -W / 2; gx <= W / 2; gx += 90) {
    gridNode.add(
      <Line
        points={[
          [gx, -H / 2],
          [gx, H / 2],
        ]}
        stroke="rgba(148,163,184,0.06)"
        lineWidth={1}
      />,
    );
  }
  for (let gy = -H / 2; gy <= H / 2; gy += 90) {
    gridNode.add(
      <Line
        points={[
          [-W / 2, gy],
          [W / 2, gy],
        ]}
        stroke="rgba(148,163,184,0.06)"
        lineWidth={1}
      />,
    );
  }
  view.add(gridNode);

  // Deterministic ambient floating particles
  for (const p of PARTICLES) {
    view.add(
      <Circle
        size={p.r * 2}
        fill={p.color}
        opacity={() => 0.14 + 0.14 * Math.sin(time() * 2.2 + p.phase)}
        x={() => p.x + Math.sin(time() * 0.9 + p.phase) * 24}
        y={() => {
          const raw = p.y - time() * p.speed;
          return ((((raw + H / 2) % H) + H) % H) - H / 2;
        }}
      />,
    );
  }

  // Masthead
  view.add(
    <Node y={-H / 2 + 138}>
      <Circle x={-W / 2 + 98} size={14} fill="#34d399" />
      <Txt
        x={-W / 2 + 124}
        offset={[-1, 0]}
        text="CANARY v1 · 9:16"
        fontFamily="Cascadia Mono"
        fontSize={24}
        fill="#94a3b8"
      />
      <Rect
        x={W / 2 - 220}
        width={260}
        height={48}
        radius={24}
        fill="rgba(15,23,42,0.84)"
        stroke="rgba(56,189,248,0.45)"
        lineWidth={2}
      >
        <Txt
          text={() => {
            const t = time();
            const b = t < 2.0 ? 1 : t < 4.5 ? 2 : t < 7.5 ? 3 : 4;
            return `BEAT ${b}/4 · ${t.toFixed(2)}s`;
          }}
          fontFamily="Cascadia Mono"
          fontSize={22}
          fill="#38bdf8"
        />
      </Rect>
    </Node>,
  );

  // Footer progress bar
  view.add(
    <Node y={H / 2 - 216}>
      <Rect
        width={W - 180}
        height={8}
        radius={4}
        fill="rgba(148,163,184,0.18)"
      />
      <Rect
        x={() => -(W - 180) / 2 + ((W - 180) * (time() / 10)) / 2}
        width={() => Math.max(8, (W - 180) * (time() / 10))}
        height={8}
        radius={4}
        fill="#38bdf8"
      />
      <Txt
        x={-W / 2 + 90}
        y={34}
        offset={[-1, 0]}
        text="motion-canvas"
        fontFamily="Cascadia Mono"
        fontSize={22}
        fill="#64748b"
      />
      <Txt
        x={W / 2 - 90}
        y={34}
        offset={[1, 0]}
        text={() =>
          `FRAME ${String(Math.min(300, Math.floor(time() * 30) + 1)).padStart(3, "0")} / 300`
        }
        fontFamily="Cascadia Mono"
        fontSize={22}
        fill="#64748b"
      />
    </Node>,
  );

  // ================= BEAT 1: TITLE HOOK (0.0 - 2.0s) =================
  const b1 = createRef<Node>();
  const b1Eye = createRef<Txt>();
  const b1W1 = createRef<Txt>();
  const b1W2 = createRef<Txt>();
  const b1Ul = createRef<Rect>();
  const b1Badge = createRef<Rect>();

  view.add(
    <Node ref={b1}>
      <Txt
        ref={b1Eye}
        y={-228}
        text="SPRINT 05 · GENERATOR TIMELINE"
        fontFamily="Cascadia Mono"
        fontSize={26}
        fill="#38bdf8"
        opacity={0}
      />
      <Txt
        ref={b1W1}
        y={-96}
        text="VIDEO"
        fontFamily="Inter"
        fontWeight={800}
        fontSize={136}
        fill="#f8fafc"
        scale={0.82}
        opacity={0}
      />
      <Txt
        ref={b1W2}
        y={42}
        text="ENGINE"
        fontFamily="Inter"
        fontWeight={800}
        fontSize={136}
        fill="#38bdf8"
        scale={0.82}
        opacity={0}
      />
      <Rect y={142} width={580} height={12} radius={6} fill="rgba(148,163,184,0.18)">
        <Rect
          ref={b1Ul}
          x={-290}
          offset={[-1, 0]}
          width={0}
          height={12}
          radius={6}
          fill="#38bdf8"
        />
      </Rect>
      <Rect
        ref={b1Badge}
        y={236}
        width={650}
        height={76}
        radius={18}
        fill="rgba(15,23,42,0.88)"
        stroke="rgba(167,139,250,0.48)"
        lineWidth={2}
        opacity={0}
      >
        <Txt
          text="motion-canvas · @motion-canvas/2d"
          fontFamily="Cascadia Mono"
          fontSize={27}
          fill="#e2e8f0"
        />
      </Rect>
    </Node>,
  );

  // ================= BEAT 2: CHARACTER / RIG (2.0 - 4.5s) =================
  const b2 = createRef<Node>();
  const charWrap = createRef<Node>();
  const b2Cap = createRef<Rect>();

  const breathY = () => Math.sin((time() - 2.0) * 3.4) * 5;
  const waveDeg = () => 52 + Math.sin((time() - 2.0) * 8.5) * 24;
  const foreDeg = () => -14 + Math.sin((time() - 2.0) * 8.5 - 0.55) * 26;
  const headDeg = () => Math.sin((time() - 2.0) * 2.2) * 3.5;
  const eyeScaleY = () => {
    const lt = time() - 2.0;
    return (lt > 0.7 && lt < 0.84) || (lt > 1.85 && lt < 1.98) ? 0.18 : 1;
  };

  view.add(
    <Node ref={b2} opacity={0}>
      <Txt
        y={-410}
        text="REACTIVE SIGNAL RIG"
        fontFamily="Cascadia Mono"
        fontSize={26}
        fill="#a78bfa"
      />
      <Txt
        y={-330}
        text="Pivot-Driven Wave"
        fontFamily="Inter"
        fontWeight={800}
        fontSize={66}
        fill="#f8fafc"
      />
      <Node ref={charWrap} x={-260} y={10}>
        {/* Ground shadow */}
        <Rect y={248} width={() => 236 + breathY() * 2.8} height={38} radius={19} fill="rgba(0,0,0,0.45)" />
        <Node y={breathY}>
          {/* Legs & shoes */}
          <Rect x={-31} y={168} width={38} height={128} radius={19} fill="#1e293b" stroke="#38bdf8" lineWidth={4} />
          <Rect x={31} y={168} width={38} height={128} radius={19} fill="#1e293b" stroke="#38bdf8" lineWidth={4} />
          <Rect x={-36} y={228} width={60} height={28} radius={14} fill="#38bdf8" />
          <Rect x={36} y={228} width={60} height={28} radius={14} fill="#38bdf8" />
          {/* Left resting arm */}
          <Node x={-72} y={-24} rotation={() => 10 + Math.sin((time() - 2.0) * 3.4) * 4}>
            <Rect x={-22} y={54} width={36} height={126} radius={18} fill="#334155" stroke="#64748b" lineWidth={3} />
            <Circle x={-22} y={122} size={40} fill="#f8fafc" />
          </Node>
          {/* Torso */}
          <Rect y={36} width={156} height={176} radius={44} fill="#0f172a" stroke="#a78bfa" lineWidth={5} />
          <Rect y={18} width={80} height={44} radius={14} fill="rgba(56,189,248,0.18)" stroke="#38bdf8" lineWidth={3} />
          <Circle y={18} size={18} fill="#34d399" />
          {/* Right waving arm: shoulder -> forearm -> hand pivot */}
          <Node x={74} y={-24} rotation={waveDeg}>
            <Rect y={-50} width={36} height={124} radius={18} fill="#334155" stroke="#38bdf8" lineWidth={4} />
            <Circle size={28} fill="#38bdf8" />
            <Node y={-104} rotation={foreDeg}>
              <Rect y={-44} width={32} height={106} radius={16} fill="#334155" stroke="#a78bfa" lineWidth={4} />
              <Circle y={-102} size={48} fill="#f8fafc" stroke="#38bdf8" lineWidth={3} />
              <Circle x={-12} y={-120} size={12} fill="#f8fafc" />
              <Circle x={0} y={-126} size={12} fill="#f8fafc" />
              <Circle x={12} y={-120} size={12} fill="#f8fafc" />
            </Node>
          </Node>
          {/* Head */}
          <Node y={-138} rotation={headDeg}>
            <Line points={[[0, -72], [0, -106]]} stroke="#38bdf8" lineWidth={6} lineCap="round" />
            <Circle y={-114} size={22} fill="#34d399" />
            <Rect width={156} height={138} radius={46} fill="#0f172a" stroke="#38bdf8" lineWidth={6} />
            <Rect y={-5} width={112} height={58} radius={22} fill="#020617" stroke="#334155" lineWidth={3} />
            <Circle x={-26} y={-5} size={19} fill="#38bdf8" scaleY={eyeScaleY} />
            <Circle x={26} y={-5} size={19} fill="#38bdf8" scaleY={eyeScaleY} />
            <Line
              points={[
                [-20, 32],
                [0, 44],
                [20, 32],
              ]}
              radius={14}
              stroke="#34d399"
              lineWidth={5}
              lineCap="round"
            />
          </Node>
        </Node>
      </Node>
      <Rect
        ref={b2Cap}
        y={346}
        width={800}
        height={76}
        radius={20}
        fill="rgba(15,23,42,0.92)"
        stroke="rgba(52,211,153,0.48)"
        lineWidth={2}
        opacity={0}
      >
        <Txt
          text="Shoulder → Elbow → Hand · Breath & Blink"
          fontFamily="Inter"
          fontWeight={600}
          fontSize={31}
          fill="#f8fafc"
        />
      </Rect>
    </Node>,
  );

  // ================= BEAT 3: DIAGRAM & DATA (4.5 - 7.5s) =================
  const b3 = createRef<Node>();
  const n1 = createRef<Rect>();
  const n2 = createRef<Rect>();
  const n3 = createRef<Rect>();
  const e1 = createRef<Line>();
  const e2 = createRef<Line>();
  const subOpacity = createSignal(0);
  const countVal = createSignal(0);
  const bar1H = createSignal(4);
  const bar2H = createSignal(4);
  const bar3H = createSignal(4);

  view.add(
    <Node ref={b3} opacity={0}>
      <Txt
        y={-392}
        text="PIPELINE & DATA"
        fontFamily="Cascadia Mono"
        fontSize={26}
        fill="#34d399"
      />
      <Txt
        y={-310}
        text="Nodes → Edges → Flow"
        fontFamily="Inter"
        fontWeight={800}
        fontSize={66}
        fill="#f8fafc"
      />
      <Node y={-110}>
        {/* Guide lines */}
        <Line points={[[-236, 0], [-108, 0]]} stroke="rgba(148,163,184,0.24)" lineWidth={6} lineDash={[10, 10]} />
        <Line points={[[108, 0], [236, 0]]} stroke="rgba(148,163,184,0.24)" lineWidth={6} lineDash={[10, 10]} />
        {/* Drawn edges */}
        <Line ref={e1} points={[[-236, 0], [-108, 0]]} stroke="#38bdf8" lineWidth={7} lineCap="round" end={0} />
        <Line ref={e2} points={[[108, 0], [236, 0]]} stroke="#a78bfa" lineWidth={7} lineCap="round" end={0} />
        {/* Traveling signal dot */}
        <Circle
          size={24}
          fill="#f8fafc"
          stroke="#38bdf8"
          lineWidth={4}
          opacity={() => (time() >= 5.35 && time() <= 7.55 ? 1 : 0)}
          x={() => {
            const cyc = ((Math.max(0, time() - 5.35) * 1.1) % 2);
            return cyc < 1
              ? -236 + 128 * easeInOutCubic(cyc)
              : 108 + 128 * easeInOutCubic(cyc - 1);
          }}
        />
        {/* Node cards */}
        <Rect ref={n1} x={-343} width={214} height={156} radius={28} fill="#111827" stroke="#38bdf8" lineWidth={5} scale={0.01}>
          <Txt y={-12} text="INPUT" fontFamily="Inter" fontWeight={700} fontSize={32} fill="#f8fafc" />
          <Txt y={28} text="TSX Scene" fontFamily="Cascadia Mono" fontSize={18} fill="#94a3b8" opacity={subOpacity} />
        </Rect>
        <Rect ref={n2} x={0} width={214} height={156} radius={28} fill="#111827" stroke="#a78bfa" lineWidth={5} scale={0.01}>
          <Txt y={-12} text="CANVAS" fontFamily="Inter" fontWeight={700} fontSize={32} fill="#f8fafc" />
          <Txt y={28} text="Generators" fontFamily="Cascadia Mono" fontSize={18} fill="#94a3b8" opacity={subOpacity} />
        </Rect>
        <Rect ref={n3} x={343} width={214} height={156} radius={28} fill="#111827" stroke="#34d399" lineWidth={5} scale={0.01}>
          <Txt y={-12} text="MP4" fontFamily="Inter" fontWeight={700} fontSize={32} fill="#f8fafc" />
          <Txt y={28} text="H.264 30fps" fontFamily="Cascadia Mono" fontSize={18} fill="#94a3b8" opacity={subOpacity} />
        </Rect>
      </Node>

      {/* Metric card + 3 staggered bars */}
      <Rect y={185} width={900} height={268} radius={28} fill="rgba(15,23,42,0.88)" stroke="rgba(56,189,248,0.38)" lineWidth={2}>
        <Txt x={-404} y={-72} offset={[-1, 0]} text="TARGET BENCHMARK" fontFamily="Cascadia Mono" fontSize={24} fill="#94a3b8" />
        <Txt
          x={-404}
          y={10}
          offset={[-1, 0]}
          text={() => Math.round(countVal()).toLocaleString("en-US")}
          fontFamily="Inter"
          fontWeight={800}
          fontSize={96}
          fill="#38bdf8"
        />
        <Txt x={-404} y={84} offset={[-1, 0]} text="frames · ops / sec" fontFamily="Inter" fontSize={28} fill="#cbd5e1" />

        <Rect x={205} y={() => 92 - bar1H() / 2} width={54} height={bar1H} radius={[12, 12, 4, 4]} fill="#38bdf8" />
        <Rect x={281} y={() => 92 - bar2H() / 2} width={54} height={bar2H} radius={[12, 12, 4, 4]} fill="#a78bfa" />
        <Rect x={357} y={() => 92 - bar3H() / 2} width={54} height={bar3H} radius={[12, 12, 4, 4]} fill="#34d399" />
      </Rect>
    </Node>,
  );

  // ================= BEAT 4: DEPTH & END CARD (7.5 - 10.0s) =================
  const b4 = createRef<Node>();
  const cardStack = createRef<Node>();
  const shimmer = createRef<Rect>();

  view.add(
    <Node ref={b4} opacity={0}>
      <Node ref={cardStack} y={120} scale={0.86}>
        <Rect x={36} y={42} rotation={3} width={820} height={560} radius={40} fill="#1e1b4b" stroke="rgba(167,139,250,0.4)" lineWidth={2} opacity={0.65} />
        <Rect x={18} y={21} rotation={1.5} width={820} height={560} radius={40} fill="#0f172a" stroke="rgba(56,189,248,0.45)" lineWidth={2} opacity={0.85} />
        <Rect width={820} height={560} radius={40} fill="#0f182a" stroke="#38bdf8" lineWidth={3} clip>
          <Rect ref={shimmer} x={-560} rotation={18} width={160} height={900} fill="rgba(56,189,248,0.14)" />
          <Txt y={-158} text="BENCHMARK READY" fontFamily="Cascadia Mono" fontSize={26} fill="#34d399" />
          <Txt y={-62} text="Motion Canvas" fontFamily="Inter" fontWeight={800} fontSize={80} fill="#f8fafc" />
          <Txt y={24} text="TypeScript Generator Timeline Engine" fontFamily="Inter" fontSize={32} fill="#94a3b8" />
          <Rect y={110} width={560} height={62} radius={31} fill="rgba(56,189,248,0.16)" stroke="#38bdf8" lineWidth={2}>
            <Txt text="@motion-canvas/2d@3.17.2 · MIT" fontFamily="Cascadia Mono" fontSize={23} fill="#38bdf8" />
          </Rect>
          <Txt y={196} text="Live Studio Editor · Reactive Signals" fontFamily="Cascadia Mono" fontSize={22} fill="#64748b" />
        </Rect>
      </Node>
    </Node>,
  );

  // ================= MASTER GENERATOR TIMELINE (exact 10.0s) =================
  yield* all(
    // Continuous 0->10s reactive clock
    time(10, 10, linear),

    // Beat 1 (0.0 - 2.0s)
    all(
      b1W1().opacity(1, 0.35),
      b1W1().scale(1, 0.65, easeOutBack),
      b1W1().y(-96, 0.65, easeOutBack),
      delay(0.18, all(b1W2().opacity(1, 0.35), b1W2().scale(1, 0.65, easeOutBack))),
      delay(0.22, b1Eye().opacity(1, 0.45, easeOutCubic)),
      delay(0.25, b1Badge().opacity(1, 0.45, easeOutCubic)),
      delay(0.35, b1Ul().width(580, 0.6, easeOutCubic)),
      delay(1.82, b1().opacity(0, 0.28, easeInOutCubic)),
    ),

    // Beat 2 (2.0 - 4.5s)
    delay(
      2.0,
      all(
        b2().opacity(1, 0.42, easeOutCubic),
        charWrap().x(0, 0.55, easeOutBack),
        delay(0.35, b2Cap().opacity(1, 0.42, easeOutCubic)),
        delay(2.25, b2().opacity(0, 0.3, easeInOutCubic)),
      ),
    ),

    // Beat 3 (4.5 - 7.5s)
    delay(
      4.5,
      all(
        b3().opacity(1, 0.32, easeOutCubic),
        n1().scale(1, 0.42, easeOutBack),
        delay(0.18, n2().scale(1, 0.42, easeOutBack)),
        delay(0.36, n3().scale(1, 0.42, easeOutBack)),
        delay(0.6, e1().end(1, 0.55, easeInOutCubic)),
        delay(0.95, e2().end(1, 0.55, easeInOutCubic)),
        delay(1.05, subOpacity(1, 0.45, easeOutCubic)),
        delay(0.35, countVal(1280, 1.8, easeOutCubic)),
        delay(0.65, bar1H(112, 0.65, easeOutBack)),
        delay(0.8, bar2H(150, 0.65, easeOutBack)),
        delay(0.95, bar3H(184, 0.65, easeOutBack)),
        delay(2.72, b3().opacity(0, 0.32, easeInOutCubic)),
      ),
    ),

    // Beat 4 (7.5 - 10.0s)
    delay(
      7.5,
      all(
        b4().opacity(1, 0.32, easeOutCubic),
        cardStack().y(0, 0.85, easeOutBack),
        cardStack().scale(1, 0.85, easeOutBack),
        delay(0.5, shimmer().x(640, 1.4, easeInOutCubic)),
        delay(2.05, b4().opacity(0, 0.42, easeInOutCubic)),
      ),
    ),
  );
});
