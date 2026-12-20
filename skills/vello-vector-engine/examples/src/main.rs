use std::f64::consts::PI;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::Arc;
use std::time::Instant;

use pollster::FutureExt as _;
use skrifa::MetadataProvider as _;
use skrifa::instance::{LocationRef, Size};
use vello::kurbo::{
    Affine, BezPath, Cap, Circle, Line, Point, Rect, RoundedRect, Stroke,
};
use vello::peniko::{
    Blob, Brush, Color, ColorStop, Extend, Fill, FontData, Gradient,
};
use vello::wgpu;
use vello::{AaConfig, AaSupport, Glyph, RenderParams, Renderer, RendererOptions, Scene};

const WIDTH: u32 = 1080;
const HEIGHT: u32 = 1920;
const FPS: f64 = 30.0;
const TOTAL_FRAMES: usize = 300;

fn c_rgba(r: u8, g: u8, b: u8, a: f64) -> Color {
    Color::from_rgba8(r, g, b, (a.clamp(0.0, 1.0) * 255.0).round() as u8)
}

fn clamp01(x: f64) -> f64 {
    x.clamp(0.0, 1.0)
}

fn range(t: f64, start: f64, end: f64) -> f64 {
    clamp01((t - start) / (end - start))
}

fn ease_out_cubic(x: f64) -> f64 {
    let k = 1.0 - clamp01(x);
    1.0 - k * k * k
}

fn ease_in_out_cubic(x: f64) -> f64 {
    let x = clamp01(x);
    if x < 0.5 {
        4.0 * x * x * x
    } else {
        1.0 - (-2.0 * x + 2.0).powi(3) / 2.0
    }
}

fn ease_out_back(x: f64) -> f64 {
    let k = clamp01(x) - 1.0;
    let s = 1.35;
    1.0 + (s + 1.0) * k * k * k + s * k * k
}

struct FontFace {
    data: FontData,
    bytes: Arc<Vec<u8>>,
}

impl FontFace {
    fn load(path: &Path) -> Self {
        let raw = std::fs::read(path)
            .unwrap_or_else(|e| panic!("failed to read font {}: {e}", path.display()));
        let arc = Arc::new(raw);
        let blob = Blob::new(Arc::clone(&arc) as Arc<dyn AsRef<[u8]> + Send + Sync>);
        Self {
            data: FontData::new(blob, 0),
            bytes: arc,
        }
    }

    fn layout(&self, text: &str, size: f32) -> (Vec<Glyph>, f64) {
        let font = skrifa::FontRef::from_index(self.bytes.as_slice(), 0).expect("valid TTF");
        let charmap = font.charmap();
        let glyph_metrics = font.glyph_metrics(Size::new(size), LocationRef::default());
        let mut pen_x = 0.0_f64;
        let mut out = Vec::with_capacity(text.len());
        for ch in text.chars() {
            if let Some(gid) = charmap.map(ch) {
                let adv = glyph_metrics.advance_width(gid).unwrap_or(size * 0.5) as f64;
                out.push(Glyph {
                    id: gid.to_u32(),
                    x: pen_x as f32,
                    y: 0.0,
                });
                pen_x += adv;
            }
        }
        (out, pen_x)
    }
}

fn draw_text(
    scene: &mut Scene,
    font: &FontFace,
    text: &str,
    size: f32,
    x: f64,
    y_baseline: f64,
    brush: &Brush,
    centered: bool,
) {
    let (glyphs, width) = font.layout(text, size);
    let ox = if centered { x - width * 0.5 } else { x };
    let t = Affine::translate((ox, y_baseline));
    scene
        .draw_glyphs(&font.data)
        .font_size(size)
        .transform(t)
        .brush(brush)
        .draw(Fill::NonZero, glyphs.into_iter());
}

fn draw_text_solid(
    scene: &mut Scene,
    font: &FontFace,
    text: &str,
    size: f32,
    x: f64,
    y_baseline: f64,
    color: Color,
    centered: bool,
) {
    draw_text(scene, font, text, size, x, y_baseline, &Brush::Solid(color), centered);
}

fn grad_linear(p0: Point, p1: Point, stops: &[ColorStop]) -> Brush {
    Brush::Gradient(Gradient::new_linear(p0, p1).with_stops(stops).with_extend(Extend::Pad))
}

fn grad_radial(center: Point, radius: f32, stops: &[ColorStop]) -> Brush {
    Brush::Gradient(
        Gradient::new_radial(center, radius)
            .with_stops(stops)
            .with_extend(Extend::Pad),
    )
}

fn stop(offset: f32, color: Color) -> ColorStop {
    ColorStop {
        offset,
        color: color.into(),
    }
}

fn arc_path(cx: f64, cy: f64, r: f64, start_ang: f64, sweep_ang: f64, segs: usize) -> BezPath {
    let mut p = BezPath::new();
    for i in 0..=segs {
        let a = start_ang + sweep_ang * (i as f64 / segs as f64);
        let pt = Point::new(cx + a.cos() * r, cy + a.sin() * r);
        if i == 0 {
            p.move_to(pt);
        } else {
            p.line_to(pt);
        }
    }
    p
}

fn build_scene(
    scene: &mut Scene,
    frame: usize,
    inter_reg: &FontFace,
    inter_bold: &FontFace,
    mono: &FontFace,
) {
    scene.reset();
    let t = frame as f64 / FPS;
    let w = WIDTH as f64;
    let h = HEIGHT as f64;

    // Rich deep-slate gradient background
    let bg = grad_linear(
        Point::new(0.0, 0.0),
        Point::new(w, h),
        &[
            stop(0.0, c_rgba(8, 12, 24, 1.0)),
            stop(0.52, c_rgba(12, 20, 42, 1.0)),
            stop(1.0, c_rgba(7, 11, 22, 1.0)),
        ],
    );
    scene.fill(Fill::NonZero, Affine::IDENTITY, &bg, None, &Rect::new(0.0, 0.0, w, h));

    // Ambient GPU-native radial nebula glow orbs
    let orb1_x = 240.0 + (t * 0.55).sin() * 90.0;
    let orb1_y = 430.0 + (t * 0.42).cos() * 70.0;
    let orb1 = grad_radial(
        Point::new(orb1_x, orb1_y),
        470.0,
        &[
            stop(0.0, c_rgba(56, 189, 248, 0.22)),
            stop(0.6, c_rgba(56, 189, 248, 0.05)),
            stop(1.0, c_rgba(56, 189, 248, 0.0)),
        ],
    );
    scene.fill(Fill::NonZero, Affine::IDENTITY, &orb1, None, &Circle::new((orb1_x, orb1_y), 470.0));

    let orb2_x = 850.0 + (t * 0.48).cos() * 85.0;
    let orb2_y = 1410.0 + (t * 0.37).sin() * 75.0;
    let orb2 = grad_radial(
        Point::new(orb2_x, orb2_y),
        490.0,
        &[
            stop(0.0, c_rgba(167, 139, 250, 0.20)),
            stop(0.6, c_rgba(167, 139, 250, 0.04)),
            stop(1.0, c_rgba(167, 139, 250, 0.0)),
        ],
    );
    scene.fill(Fill::NonZero, Affine::IDENTITY, &orb2, None, &Circle::new((orb2_x, orb2_y), 490.0));

    // Subtle precision dot/line grid
    let grid_stroke = Stroke::new(1.0);
    let grid_col = c_rgba(148, 163, 184, 0.045);
    for gx in (90..1080).step_by(90) {
        scene.stroke(&grid_stroke, Affine::IDENTITY, grid_col, None, &Line::new((gx as f64, 0.0), (gx as f64, h)));
    }
    for gy in (90..1920).step_by(90) {
        scene.stroke(&grid_stroke, Affine::IDENTITY, grid_col, None, &Line::new((0.0, gy as f64), (w, gy as f64)));
    }

    // Floating GPU-sharp geometric sparks
    for i in 0..24 {
        let fi = i as f64;
        let px = ((fi * 173.13 + (t * (0.4 + (fi % 5.0) * 0.1) + fi).sin() * 28.0) % (w - 80.0)) + 40.0;
        let py = (fi * 297.7 - t * (32.0 + (fi % 4.0) * 14.0)).rem_euclid(h);
        let r = 2.0 + (fi % 3.0) * 1.4;
        let col = match i % 3 {
            0 => c_rgba(56, 189, 248, 0.28),
            1 => c_rgba(167, 139, 250, 0.26),
            _ => c_rgba(52, 211, 153, 0.24),
        };
        scene.fill(Fill::NonZero, Affine::IDENTITY, col, None, &Circle::new((px, py), r));
    }

    // Persistent Top HUD (Reels safe zone)
    let beat_idx = if t < 2.0 { 1 } else if t < 4.5 { 2 } else if t < 7.5 { 3 } else { 4 };
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(52, 211, 153, 1.0), None, &Circle::new((98.0, 138.0), 7.0));
    draw_text_solid(scene, mono, "CANARY v1 · 9:16", 24.0, 118.0, 146.0, c_rgba(148, 163, 184, 1.0), false);

    let chip_txt = format!("BEAT {beat_idx}/4 · {t:.2}s");
    let chip_rect = RoundedRect::new(728.0, 114.0, 990.0, 162.0, 24.0);
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, 0.85), None, &chip_rect);
    scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, c_rgba(56, 189, 248, 0.60), None, &chip_rect);
    draw_text_solid(scene, mono, &chip_txt, 22.0, 859.0, 145.0, c_rgba(56, 189, 248, 1.0), true);

    // Persistent Bottom Progress Bar
    let bar_y = h - 220.0;
    let bar_w = w - 180.0;
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(148, 163, 184, 0.22), None, &RoundedRect::new(90.0, bar_y, 90.0 + bar_w, bar_y + 8.0, 4.0));
    let pw = (bar_w * (frame as f64 / (TOTAL_FRAMES - 1) as f64)).max(8.0);
    let pgrad = grad_linear(
        Point::new(90.0, bar_y),
        Point::new(90.0 + pw, bar_y),
        &[stop(0.0, c_rgba(56, 189, 248, 1.0)), stop(1.0, c_rgba(167, 139, 250, 1.0))],
    );
    scene.fill(Fill::NonZero, Affine::IDENTITY, &pgrad, None, &RoundedRect::new(90.0, bar_y, 90.0 + pw, bar_y + 8.0, 4.0));
    draw_text_solid(scene, mono, "vello-rust (wgpu compute)", 22.0, 90.0, bar_y + 42.0, c_rgba(100, 116, 139, 1.0), false);
    let ftxt = format!("FRAME {:03} / {TOTAL_FRAMES}", frame + 1);
    let (_, fw) = mono.layout(&ftxt, 22.0);
    draw_text_solid(scene, mono, &ftxt, 22.0, 990.0 - fw, bar_y + 42.0, c_rgba(100, 116, 139, 1.0), false);

    // =========================================================================
    // BEAT 1 (0.0 - 2.0s): Orbital Vector Halo & Kinetic Title
    // =========================================================================
    if t < 2.15 {
        let out_k = range(t, 1.80, 2.12);
        let op = 1.0 - out_k;
        let pop = ease_out_back(range(t, 0.0, 0.55));
        let cx = 540.0;
        let cy = 940.0;

        // Soft GPU blurred halo glow behind title
        scene.draw_blurred_rounded_rect(
            Affine::IDENTITY,
            Rect::new(cx - 260.0, cy - 260.0, cx + 260.0, cy + 260.0),
            c_rgba(56, 189, 248, 0.14 * op),
            260.0,
            60.0,
        );

        // Counter-rotating precision orbital rings
        let r1 = 382.0 * pop;
        let r2 = 434.0 * pop;
        scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, c_rgba(56, 189, 248, 0.20 * op), None, &Circle::new((cx, cy), r1));
        scene.stroke(&Stroke::new(1.5), Affine::IDENTITY, c_rgba(167, 139, 250, 0.16 * op), None, &Circle::new((cx, cy), r2));

        let a1 = t * 1.4 - 0.6;
        let arc1 = arc_path(cx, cy, r1, a1, PI * 0.72, 64);
        scene.stroke(&Stroke::new(6.0).with_caps(Cap::Round), Affine::IDENTITY, c_rgba(56, 189, 248, 0.90 * op), None, &arc1);
        let h1 = (cx + (a1 + PI * 0.72).cos() * r1, cy + (a1 + PI * 0.72).sin() * r1);
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(240, 249, 255, op), None, &Circle::new(h1, 9.0));

        let a2 = -t * 1.15 + 2.2;
        let arc2 = arc_path(cx, cy, r2, a2, PI * 0.55, 56);
        scene.stroke(&Stroke::new(4.5).with_caps(Cap::Round), Affine::IDENTITY, c_rgba(167, 139, 250, 0.85 * op), None, &arc2);
        let h2 = (cx + (a2 + PI * 0.55).cos() * r2, cy + (a2 + PI * 0.55).sin() * r2);
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(233, 213, 255, op), None, &Circle::new(h2, 7.0));

        // Typography
        draw_text_solid(scene, mono, "SPRINT 14 · VELLO GPU COMPUTE", 26.0, cx, 755.0, c_rgba(56, 189, 248, op), true);
        draw_text_solid(scene, inter_bold, "VIDEO", 136.0, cx, 895.0, c_rgba(248, 250, 252, op), true);
        let eng_grad = grad_linear(
            Point::new(260.0, 960.0),
            Point::new(820.0, 1080.0),
            &[
                stop(0.0, c_rgba(56, 189, 248, op)),
                stop(0.55, c_rgba(167, 139, 250, op)),
                stop(1.0, c_rgba(52, 211, 153, op)),
            ],
        );
        draw_text(scene, inter_bold, "ENGINE", 136.0, cx, 1038.0, &eng_grad, true);

        let badge_op = op * ease_out_cubic(range(t, 0.16, 0.65));
        let b_rect = RoundedRect::new(210.0, 1112.0, 870.0, 1178.0, 33.0);
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, 0.85 * badge_op), None, &b_rect);
        scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, c_rgba(56, 189, 248, 0.50 * badge_op), None, &b_rect);
        draw_text_solid(scene, mono, "Rust · wgpu · vello 0.12.1", 26.0, cx, 1154.0, c_rgba(226, 232, 240, badge_op), true);
    }
    // =========================================================================
    // BEAT 2 (2.0 - 4.5s): Articulated Vector Robot Mascot (Waving Outward!)
    // =========================================================================
    else if t < 4.58 {
        let lt = t - 2.0;
        let op = ease_out_cubic(range(t, 2.0, 2.32)) * (1.0 - range(t, 4.24, 4.56));
        let enter_x = -220.0 * (1.0 - ease_out_back(range(lt, 0.0, 0.52)));
        let breath = (lt * 3.2).sin() * 6.0;
        let cx = 540.0 + enter_x;
        let cy = 965.0 + breath;

        draw_text_solid(scene, mono, "PURE RUST VECTOR RIG", 26.0, 540.0, 480.0, c_rgba(167, 139, 250, op), true);
        draw_text_solid(scene, inter_bold, "Zero-Browser Mascot", 66.0, 540.0, 558.0, c_rgba(248, 250, 252, op), true);

        // Ground shadow glow
        scene.draw_blurred_rounded_rect(
            Affine::IDENTITY,
            Rect::new(cx - 125.0, 1218.0, cx + 125.0, 1244.0),
            c_rgba(56, 189, 248, 0.25 * op),
            16.0,
            18.0,
        );

        // Legs + feet
        for lx in [cx - 42.0, cx + 42.0] {
            let leg = RoundedRect::new(lx - 19.0, cy + 128.0, lx + 19.0, cy + 236.0, 16.0);
            scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(30, 41, 59, op), None, &leg);
            scene.stroke(&Stroke::new(3.0), Affine::IDENTITY, c_rgba(56, 189, 248, 0.70 * op), None, &leg);
            let foot = RoundedRect::new(lx - 28.0, cy + 226.0, lx + 28.0, cy + 258.0, 14.0);
            scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(51, 65, 85, op), None, &foot);
            scene.stroke(&Stroke::new(3.0), Affine::IDENTITY, c_rgba(52, 211, 153, 0.75 * op), None, &foot);
        }

        // Left resting arm
        let la = 0.22 + 0.06 * (lt * 3.2).sin();
        let l_tf = Affine::rotate_about(la, Point::new(cx - 98.0, cy - 12.0));
        let l_arm = RoundedRect::new(cx - 116.0, cy - 12.0, cx - 80.0, cy + 112.0, 18.0);
        scene.fill(Fill::NonZero, l_tf, c_rgba(30, 41, 59, op), None, &l_arm);
        scene.stroke(&Stroke::new(3.5), l_tf, c_rgba(56, 189, 248, 0.85 * op), None, &l_arm);

        // Right WAVING arm (shoulder -> elbow -> forearm -> glowing hand outward-right!)
        let sh = Point::new(cx + 96.0, cy - 14.0);
        // In Y-down screen coords, positive rotate swings (0,-108) -> RIGHT (+x, -y)
        let wave_a = 1.02 + 0.24 * (lt * 8.2).sin();
        let fore_a = -0.35 + 0.42 * (lt * 8.2 - 0.55).sin();
        let sh_tf = Affine::translate((sh.x, sh.y)) * Affine::rotate(wave_a);
        let upper = RoundedRect::new(-18.0, -108.0, 18.0, 14.0, 18.0);
        scene.fill(Fill::NonZero, sh_tf, c_rgba(30, 41, 59, op), None, &upper);
        scene.stroke(&Stroke::new(3.5), sh_tf, c_rgba(167, 139, 250, 0.95 * op), None, &upper);
        let elb_tf = sh_tf * Affine::translate((0.0, -96.0)) * Affine::rotate(fore_a);
        let fore = RoundedRect::new(-16.0, -92.0, 16.0, 14.0, 16.0);
        scene.fill(Fill::NonZero, elb_tf, c_rgba(30, 41, 59, op), None, &fore);
        scene.stroke(&Stroke::new(3.5), elb_tf, c_rgba(52, 211, 153, 0.95 * op), None, &fore);
        scene.fill(Fill::NonZero, elb_tf, c_rgba(56, 189, 248, 0.30 * op), None, &Circle::new((0.0, -98.0), 34.0));
        scene.fill(Fill::NonZero, elb_tf, c_rgba(52, 211, 153, op), None, &Circle::new((0.0, -98.0), 21.0));
        // Subtle wave motion arcs beside hand
        let w_arc = arc_path(0.0, -98.0, 48.0, -PI * 0.85, PI * 0.55, 24);
        scene.stroke(&Stroke::new(3.5).with_caps(Cap::Round), elb_tf, c_rgba(56, 189, 248, (0.4 + 0.4 * (lt * 8.2).sin().abs()) * op), None, &w_arc);

        // Torso with gradient & soft shadow
        let torso_rect = Rect::new(cx - 88.0, cy - 52.0, cx + 88.0, cy + 132.0);
        scene.draw_blurred_rounded_rect(Affine::IDENTITY, torso_rect, c_rgba(0, 0, 0, 0.45 * op), 32.0, 18.0);
        let torso = RoundedRect::from_rect(torso_rect, 32.0);
        let torso_g = grad_linear(
            Point::new(cx - 88.0, cy - 52.0),
            Point::new(cx + 88.0, cy + 132.0),
            &[stop(0.0, c_rgba(30, 41, 59, op)), stop(1.0, c_rgba(15, 23, 42, op))],
        );
        scene.fill(Fill::NonZero, Affine::IDENTITY, &torso_g, None, &torso);
        scene.stroke(&Stroke::new(4.0), Affine::IDENTITY, c_rgba(56, 189, 248, 0.90 * op), None, &torso);

        // Pulsing glowing chest core
        let core_r = 22.0 + 4.5 * (lt * 6.0).sin();
        scene.draw_blurred_rounded_rect(
            Affine::IDENTITY,
            Rect::new(cx - 28.0, cy + 10.0, cx + 28.0, cy + 66.0),
            c_rgba(56, 189, 248, 0.45 * op),
            28.0,
            18.0,
        );
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(56, 189, 248, op), None, &Circle::new((cx, cy + 38.0), core_r));
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(224, 242, 254, op), None, &Circle::new((cx, cy + 38.0), core_r * 0.48));

        // Antenna
        scene.stroke(&Stroke::new(5.0).with_caps(Cap::Round), Affine::IDENTITY, c_rgba(148, 163, 184, op), None, &Line::new((cx, cy - 208.0), (cx, cy - 266.0)));
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(167, 139, 250, 0.35 * op), None, &Circle::new((cx, cy - 274.0), 26.0));
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(167, 139, 250, op), None, &Circle::new((cx, cy - 274.0), 13.0));

        // Head visor
        let head = RoundedRect::new(cx - 88.0, cy - 210.0, cx + 88.0, cy - 72.0, 34.0);
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, op), None, &head);
        scene.stroke(&Stroke::new(4.0), Affine::IDENTITY, c_rgba(167, 139, 250, 0.90 * op), None, &head);
        let visor = RoundedRect::new(cx - 66.0, cy - 186.0, cx + 66.0, cy - 102.0, 22.0);
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(8, 14, 28, op), None, &visor);

        // Blinking eyes + friendly smile arc
        let blink = if (0.72..0.86).contains(&lt) || (1.82..1.96).contains(&lt) { 0.14 } else { 1.0 };
        for ex in [cx - 30.0, cx + 30.0] {
            let e_h = 14.0 * blink;
            let eye = RoundedRect::new(ex - 13.0, cy - 150.0 - e_h, ex + 13.0, cy - 150.0 + e_h, 12.0);
            scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(52, 211, 153, op), None, &eye);
        }
        let smile = arc_path(cx, cy - 126.0, 18.0, PI * 0.18, PI * 0.64, 20);
        scene.stroke(&Stroke::new(4.0).with_caps(Cap::Round), Affine::IDENTITY, c_rgba(56, 189, 248, op), None, &smile);

        // Bottom caption pill
        let pill = RoundedRect::new(156.0, 1300.0, 924.0, 1374.0, 22.0);
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, 0.88 * op), None, &pill);
        scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, c_rgba(52, 211, 153, 0.60 * op), None, &pill);
        draw_text_solid(scene, inter_bold, "Bezier Paths · Analytic Blur · GPU Glyphs", 30.0, 540.0, 1347.0, c_rgba(248, 250, 252, op), true);
    }
    // =========================================================================
    // BEAT 3 (4.5 - 7.5s): 3-Node Vector Pipeline + Counter + Bars
    // =========================================================================
    else if t < 7.58 {
        let lt = t - 4.5;
        let op = ease_out_cubic(range(t, 4.5, 4.82)) * (1.0 - range(t, 7.22, 7.55));
        draw_text_solid(scene, mono, "COMPUTE VECTOR PIPELINE", 26.0, 540.0, 520.0, c_rgba(52, 211, 153, op), true);
        draw_text_solid(scene, inter_bold, "Scene → Compute → MP4", 62.0, 540.0, 598.0, c_rgba(248, 250, 252, op), true);

        let py = 820.0;
        let nodes = [
            (197.0, "INPUT", "Kurbo Scene", c_rgba(56, 189, 248, op)),
            (540.0, "VELLO", "wgpu Compute", c_rgba(167, 139, 250, op)),
            (883.0, "MP4", "H.264 30fps", c_rgba(52, 211, 153, op)),
        ];

        // Gap-only connector draw-on + glowing traveling dot
        for (i, (x0, x1)) in [(305.0, 432.0), (648.0, 775.0)].iter().enumerate() {
            let ck = ease_in_out_cubic(range(lt, 0.28 + i as f64 * 0.26, 0.90 + i as f64 * 0.26));
            let ex = x0 + (x1 - x0) * ck;
            scene.stroke(&Stroke::new(4.0).with_caps(Cap::Round), Affine::IDENTITY, c_rgba(148, 163, 184, 0.25 * op), None, &Line::new((*x0, py), (*x1, py)));
            if ck > 0.01 {
                scene.stroke(&Stroke::new(4.5).with_caps(Cap::Round), Affine::IDENTITY, c_rgba(56, 189, 248, 0.92 * op), None, &Line::new((*x0, py), (ex, py)));
            }
            let flow = (lt * 0.95 + i as f64 * 0.4).fract();
            let dx = x0 + (x1 - x0) * flow;
            scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(56, 189, 248, 0.35 * op), None, &Circle::new((dx, py), 15.0));
            scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(224, 242, 254, op), None, &Circle::new((dx, py), 6.5));
        }

        // Node cards
        for (i, (cx, title, sub, acc)) in nodes.iter().enumerate() {
            let nk = ease_out_back(range(lt, 0.08 + i as f64 * 0.14, 0.56 + i as f64 * 0.14));
            let nr = Rect::new(cx - 108.0 * nk, py - 76.0 * nk, cx + 108.0 * nk, py + 76.0 * nk);
            scene.draw_blurred_rounded_rect(Affine::IDENTITY, nr, c_rgba(0, 0, 0, 0.38 * op), 22.0, 14.0);
            let rr = RoundedRect::from_rect(nr, 22.0);
            scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, 0.92 * op), None, &rr);
            scene.stroke(&Stroke::new(3.0), Affine::IDENTITY, *acc, None, &rr);
            if nk > 0.45 {
                draw_text_solid(scene, inter_bold, title, 34.0, *cx, py - 4.0, c_rgba(248, 250, 252, op), true);
                draw_text_solid(scene, mono, sub, 19.0, *cx, py + 34.0, c_rgba(148, 163, 184, op), true);
            }
        }

        // Metric Card
        let card_r = Rect::new(92.0, 982.0, 988.0, 1248.0);
        scene.draw_blurred_rounded_rect(Affine::IDENTITY, card_r, c_rgba(0, 0, 0, 0.45 * op), 28.0, 22.0);
        let card = RoundedRect::from_rect(card_r, 28.0);
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, 0.90 * op), None, &card);
        scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, c_rgba(56, 189, 248, 0.35 * op), None, &card);

        draw_text_solid(scene, mono, "TARGET BENCHMARK", 24.0, 138.0, 1038.0, c_rgba(148, 163, 184, op), false);
        let ck = ease_out_cubic(range(lt, 0.35, 2.15));
        let num = (1280.0 * ck).round() as i32;
        let num_str = if num >= 1000 { format!("{},{:03}", num / 1000, num % 1000) } else { format!("{num}") };
        let ng = grad_linear(
            Point::new(138.0, 1060.0),
            Point::new(430.0, 1170.0),
            &[stop(0.0, c_rgba(56, 189, 248, op)), stop(1.0, c_rgba(52, 211, 153, op))],
        );
        draw_text(scene, inter_bold, &num_str, 98.0, 138.0, 1148.0, &ng, false);
        draw_text_solid(scene, inter_reg, "frames · 100% GPU compute vector", 27.0, 138.0, 1200.0, c_rgba(203, 213, 225, op), false);

        // Staggered rising gradient bars
        let bar_specs = [
            (728.0, 110.0, c_rgba(56, 189, 248, op)),
            (806.0, 148.0, c_rgba(167, 139, 250, op)),
            (884.0, 184.0, c_rgba(52, 211, 153, op)),
        ];
        for (i, (bx, max_h, bcol)) in bar_specs.iter().enumerate() {
            let bk = ease_out_back(range(lt, 0.62 + i as f64 * 0.14, 1.28 + i as f64 * 0.14));
            let bh = (max_h * bk).max(10.0);
            let br = RoundedRect::new(*bx - 24.0, 1212.0 - bh, *bx + 24.0, 1212.0, 12.0);
            let bg = grad_linear(
                Point::new(*bx, 1212.0 - bh),
                Point::new(*bx, 1212.0),
                &[stop(0.0, *bcol), stop(1.0, c_rgba(30, 41, 59, 0.85 * op))],
            );
            scene.fill(Fill::NonZero, Affine::IDENTITY, &bg, None, &br);
        }
    }
    // =========================================================================
    // BEAT 4 (7.5 - 10.0s): Layered Glass Card + Diagonal Sheen + End Card
    // =========================================================================
    else {
        let lt = t - 7.5;
        let fade_out = 1.0 - range(t, 9.55, 9.98);
        let op = ease_out_cubic(range(t, 7.5, 7.85)) * fade_out;
        let lift = (1.0 - ease_out_cubic(range(lt, 0.0, 0.68))) * 110.0;

        // Stacked back cards
        for (dx, dy, a, stroke_col) in [
            (38.0, 44.0, 0.35, c_rgba(52, 211, 153, 0.30 * op)),
            (19.0, 22.0, 0.55, c_rgba(167, 139, 250, 0.42 * op)),
        ] {
            let r = RoundedRect::new(118.0 + dx, 650.0 + lift + dy, 962.0 + dx, 1230.0 + lift + dy, 34.0);
            scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, a * op), None, &r);
            scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, stroke_col, None, &r);
        }

        // Front hero card with soft GPU drop shadow
        let f_rect = Rect::new(118.0, 650.0 + lift, 962.0, 1230.0 + lift);
        scene.draw_blurred_rounded_rect(Affine::IDENTITY, f_rect, c_rgba(0, 0, 0, 0.52 * op), 34.0, 28.0);
        let card = RoundedRect::from_rect(f_rect, 34.0);
        let card_g = grad_linear(
            Point::new(118.0, 650.0 + lift),
            Point::new(962.0, 1230.0 + lift),
            &[stop(0.0, c_rgba(18, 28, 52, 0.96 * op)), stop(1.0, c_rgba(10, 16, 34, 0.96 * op))],
        );
        scene.fill(Fill::NonZero, Affine::IDENTITY, &card_g, None, &card);

        // Diagonal specular sheen clipped cleanly to card
        let sx = 40.0 + ((lt * 460.0) % 1080.0);
        scene.push_clip_layer(Fill::NonZero, Affine::IDENTITY, &card);
        let mut sheen = BezPath::new();
        sheen.move_to(Point::new(sx, 620.0 + lift));
        sheen.line_to(Point::new(sx + 135.0, 620.0 + lift));
        sheen.line_to(Point::new(sx - 65.0, 1260.0 + lift));
        sheen.line_to(Point::new(sx - 200.0, 1260.0 + lift));
        sheen.close_path();
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(255, 255, 255, 0.055 * op), None, &sheen);
        scene.pop_layer();

        let rim = grad_linear(
            Point::new(118.0, 650.0 + lift),
            Point::new(962.0, 1230.0 + lift),
            &[
                stop(0.0, c_rgba(56, 189, 248, 0.90 * op)),
                stop(0.5, c_rgba(167, 139, 250, 0.75 * op)),
                stop(1.0, c_rgba(52, 211, 153, 0.85 * op)),
            ],
        );
        scene.stroke(&Stroke::new(3.0), Affine::IDENTITY, &rim, None, &card);

        let cy = 940.0 + lift;
        draw_text_solid(scene, mono, "BENCHMARK READY", 26.0, 540.0, cy - 122.0, c_rgba(52, 211, 153, op), true);
        let title_g = grad_linear(
            Point::new(260.0, cy - 60.0),
            Point::new(820.0, cy + 10.0),
            &[stop(0.0, c_rgba(248, 250, 252, op)), stop(1.0, c_rgba(56, 189, 248, op))],
        );
        draw_text(scene, inter_bold, "Vello Compute", 86.0, 540.0, cy - 26.0, &title_g, true);
        draw_text_solid(scene, inter_reg, "Pure Rust · wgpu GPU Vector Engine", 32.0, 540.0, cy + 48.0, c_rgba(148, 163, 184, op), true);
        draw_text_solid(scene, mono, "vello 0.12.1 · wgpu 30 · Apache-2.0/MIT", 24.0, 540.0, cy + 128.0, c_rgba(56, 189, 248, op), true);
        draw_text_solid(scene, mono, "Zero Browser · Zero Python · Zero Node", 22.0, 540.0, cy + 194.0, c_rgba(100, 116, 139, op), true);
    }
}

fn main() {
    let t_start = Instant::now();
    let skill_root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..");
    let audio_path = std::env::var("VE_AUDIO_WAV")
        .map(PathBuf::from)
        .unwrap_or_else(|_| skill_root.join("out/audio.wav"));
    let out_mp4 = std::env::var("VE_OUT_MP4")
        .map(PathBuf::from)
        .unwrap_or_else(|_| skill_root.join("out/vello-vector-engine.mp4"));

    // Load local system fonts directly into Vello GPU glyph cache
    let inter_reg = FontFace::load(Path::new(r"C:\Windows\Fonts\Inter-Regular-slnt=0.ttf"));
    let inter_bold = FontFace::load(Path::new(r"C:\Windows\Fonts\Inter-Bold-slnt=0.ttf"));
    let mono = FontFace::load(Path::new(r"C:\Windows\Fonts\CascadiaMono.ttf"));

    // Initialize headless wgpu instance + high-performance GPU adapter (RTX 4060!)
    let instance = wgpu::Instance::default();
    let adapter = instance
        .request_adapter(&wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            compatible_surface: None,
            force_fallback_adapter: false,
            apply_limit_buckets: false,
        })
        .block_on()
        .expect("No GPU adapter found");
    let info = adapter.get_info();
    println!("GPU: {} ({:?})", info.name, info.backend);

    let (device, queue) = adapter
        .request_device(&wgpu::DeviceDescriptor {
            label: Some("vello-canary-device"),
            required_features: wgpu::Features::empty(),
            required_limits: wgpu::Limits::default(),
            memory_hints: wgpu::MemoryHints::Performance,
            trace: wgpu::Trace::Off,
            experimental_features: wgpu::ExperimentalFeatures::disabled(),
        })
        .block_on()
        .expect("request_device failed");

    let mut renderer = Renderer::new(
        &device,
        RendererOptions {
            use_cpu: false,
            antialiasing_support: AaSupport::area_only(),
            num_init_threads: None,
            pipeline_cache: None,
        },
    )
    .expect("Renderer::new failed");

    let texture = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("vello-render-target"),
        size: wgpu::Extent3d {
            width: WIDTH,
            height: HEIGHT,
            depth_or_array_layers: 1,
        },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Rgba8Unorm,
        usage: wgpu::TextureUsages::STORAGE_BINDING | wgpu::TextureUsages::COPY_SRC,
        view_formats: &[],
    });
    let view = texture.create_view(&wgpu::TextureViewDescriptor::default());

    let unpadded_bpr = WIDTH * 4;
    let align = wgpu::COPY_BYTES_PER_ROW_ALIGNMENT;
    let bytes_per_row = unpadded_bpr.div_ceil(align) * align;
    let buf_size = (bytes_per_row * HEIGHT) as u64;
    let mut row_buf = vec![0u8; (unpadded_bpr * HEIGHT) as usize];
    let staging = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("vello-readback"),
        size: buf_size,
        usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
        mapped_at_creation: false,
    });

    let mut ffmpeg = Command::new("ffmpeg")
        .args([
            "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgba",
            "-s", &format!("{WIDTH}x{HEIGHT}"),
            "-r", "30",
            "-i", "pipe:0",
            "-i", audio_path.to_str().unwrap(),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest", "-movflags", "+faststart",
            out_mp4.to_str().unwrap(),
        ])
        .stdin(Stdio::piped())
        .spawn()
        .expect("failed to spawn ffmpeg");
    let mut stdin = ffmpeg.stdin.take().expect("ffmpeg stdin");

    let mut scene = Scene::new();
    let mut render_s = 0.0_f64;
    let mut write_s = 0.0_f64;

    let init_s = t_start.elapsed().as_secs_f64();
    println!("Init complete in {init_s:.2}s");

    for frame in 0..TOTAL_FRAMES {
        let g0 = Instant::now();
        build_scene(&mut scene, frame, &inter_reg, &inter_bold, &mono);
        renderer
            .render_to_texture(
                &device,
                &queue,
                &scene,
                &view,
                &RenderParams {
                    base_color: c_rgba(8, 12, 24, 1.0),
                    width: WIDTH,
                    height: HEIGHT,
                    antialiasing_method: AaConfig::Area,
                },
            )
            .expect("render_to_texture failed");

        let mut encoder = device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
            label: Some("copy-frame"),
        });
        encoder.copy_texture_to_buffer(
            texture.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &staging,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(bytes_per_row),
                    rows_per_image: Some(HEIGHT),
                },
            },
            wgpu::Extent3d {
                width: WIDTH,
                height: HEIGHT,
                depth_or_array_layers: 1,
            },
        );
        queue.submit(Some(encoder.finish()));

        let slice = staging.slice(..);
        let (tx, rx) = std::sync::mpsc::channel();
        slice.map_async(wgpu::MapMode::Read, move |res| {
            let _ = tx.send(res);
        });
        let _ = device.poll(wgpu::PollType::wait_indefinitely());
        rx.recv().unwrap().unwrap();
        render_s += g0.elapsed().as_secs_f64();

        let w0 = Instant::now();
        {
            let data = slice.get_mapped_range().expect("get_mapped_range failed");
            if bytes_per_row == unpadded_bpr {
                stdin.write_all(&data).expect("pipe write failed");
            } else {
                for y in 0..HEIGHT as usize {
                    let src = y * bytes_per_row as usize;
                    let dst = y * unpadded_bpr as usize;
                    row_buf[dst..dst + unpadded_bpr as usize]
                        .copy_from_slice(&data[src..src + unpadded_bpr as usize]);
                }
                stdin.write_all(&row_buf).expect("pipe write failed");
            }
        }
        staging.unmap();
        write_s += w0.elapsed().as_secs_f64();

        if (frame + 1) % 60 == 0 || frame + 1 == TOTAL_FRAMES {
            println!("Rendered {}/{TOTAL_FRAMES} frames ({:.2}s elapsed)", frame + 1, t_start.elapsed().as_secs_f64());
        }
    }

    drop(stdin);
    let status = ffmpeg.wait().expect("ffmpeg wait failed");
    assert!(status.success(), "ffmpeg exited with {status}");

    let total = t_start.elapsed().as_secs_f64();
    println!("DONE: {}", out_mp4.display());
    println!(
        "TIME: total={total:.2}s | init={init_s:.2}s | vello_gpu={render_s:.2}s | pipe_write={write_s:.2}s | avg_fps={:.1}",
        TOTAL_FRAMES as f64 / total
    );
}
