use std::f64::consts::PI;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::Arc;
use std::time::Instant;

use pollster::FutureExt as _;
use serde::Deserialize;
use skrifa::MetadataProvider as _;
use skrifa::instance::{LocationRef, Size as SkrifaSize};
use taffy::prelude::*;
use vello::kurbo::{Affine, BezPath, Cap, Circle, Line, Point, Rect as KRect, RoundedRect, Stroke};
use vello::peniko::{Blob, Brush, Color, ColorStop, Extend, Fill, FontData, Gradient};
use vello::wgpu;
use vello::{AaConfig, AaSupport, Glyph, RenderParams, Renderer, RendererOptions, Scene};

// =============================================================================
// Declarative JSON Scene DSL Schema
// =============================================================================

#[derive(Debug, Deserialize)]
struct SceneDoc {
    meta: Meta,
    #[serde(default)]
    ambient: Ambient,
    beats: Vec<Beat>,
}

#[derive(Debug, Deserialize)]
struct Meta {
    title: String,
    width: u32,
    height: u32,
    fps: f64,
    duration_s: f64,
    safe_zone: SafeZone,
    background: BgSpec,
    hud: HudSpec,
}

#[derive(Debug, Deserialize)]
struct SafeZone {
    top: f64,
    bottom: f64,
    left: f64,
    right: f64,
}

#[derive(Debug, Deserialize)]
struct BgSpec {
    top: String,
    mid: String,
    bottom: String,
}

#[derive(Debug, Deserialize)]
struct HudSpec {
    label: String,
    engine_tag: String,
    accent: String,
    accent2: String,
    mint: String,
}

#[derive(Debug, Default, Deserialize)]
struct Ambient {
    #[serde(default)]
    orbs: Vec<OrbSpec>,
    #[serde(default)]
    grid_step: usize,
    #[serde(default)]
    grid_alpha: f64,
    #[serde(default)]
    particle_count: usize,
    #[serde(default)]
    seed: u64,
}

#[derive(Debug, Deserialize)]
struct OrbSpec {
    x: f64,
    y: f64,
    radius: f64,
    color: String,
    alpha: f64,
    drift_x: f64,
    drift_y: f64,
    speed: f64,
}

#[derive(Debug, Deserialize)]
struct Beat {
    id: String,
    start: f64,
    end: f64,
    #[serde(default)]
    fade_in: f64,
    #[serde(default)]
    fade_out: f64,
    layers: Vec<Layer>,
}

#[derive(Debug, Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
enum Layer {
    OrbitalRings {
        cx: f64,
        cy: f64,
        r1: f64,
        r2: f64,
        color1: String,
        color2: String,
        #[serde(default = "d_glow")]
        glow: f64,
    },
    FlexStack {
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        #[serde(default = "d_col")]
        direction: String,
        #[serde(default = "d_center")]
        align: String,
        #[serde(default = "d_center")]
        justify: String,
        #[serde(default)]
        gap: f64,
        children: Vec<FlexItem>,
    },
    RobotMascot {
        cx: f64,
        cy: f64,
        #[serde(default)]
        enter_from_x: f64,
    },
    Pipeline {
        y: f64,
        nodes: Vec<PipeNode>,
    },
    MetricCard {
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        kicker: String,
        target: f64,
        caption: String,
        bars: Vec<BarSpec>,
    },
    HeroCard {
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        #[serde(default)]
        lift: f64,
        #[serde(default)]
        sheen: bool,
        kicker: String,
        title: String,
        subtitle: String,
        #[serde(default)]
        chips: Vec<ChipSpec>,
        #[serde(default)]
        footer: String,
    },
}

#[derive(Debug, Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
enum FlexItem {
    Text {
        content: String,
        font: String,
        size: f32,
        color: String,
        #[serde(default = "d_lh")]
        line_height: f32,
    },
    GradientText {
        content: String,
        font: String,
        size: f32,
        colors: Vec<String>,
        #[serde(default = "d_lh")]
        line_height: f32,
    },
    Badge {
        content: String,
        font: String,
        size: f32,
        color: String,
        bg: String,
        #[serde(default = "d_a85")]
        bg_alpha: f64,
        border: String,
        #[serde(default = "d_a6")]
        border_alpha: f64,
        #[serde(default = "d_px")]
        padding_x: f64,
        #[serde(default = "d_py")]
        padding_y: f64,
        #[serde(default = "d_rad")]
        radius: f64,
        #[serde(default)]
        enter_start: f64,
        #[serde(default)]
        enter_end: f64,
    },
}

#[derive(Debug, Deserialize)]
struct PipeNode {
    x: f64,
    title: String,
    sub: String,
    color: String,
}

#[derive(Debug, Deserialize)]
struct BarSpec {
    height: f64,
    color: String,
}

#[derive(Debug, Deserialize)]
struct ChipSpec {
    label: String,
    color: String,
}

fn d_glow() -> f64 { 0.14 }
fn d_col() -> String { "column".into() }
fn d_center() -> String { "center".into() }
fn d_lh() -> f32 { 1.18 }
fn d_a85() -> f64 { 0.85 }
fn d_a6() -> f64 { 0.6 }
fn d_px() -> f64 { 28.0 }
fn d_py() -> f64 { 14.0 }
fn d_rad() -> f64 { 24.0 }

// =============================================================================
// Color, Easing, Fonts
// =============================================================================

fn parse_hex(s: &str, alpha: f64) -> Color {
    let hex = s.trim_start_matches('#');
    let r = u8::from_str_radix(&hex[0..2], 16).unwrap_or(255);
    let g = u8::from_str_radix(&hex[2..4], 16).unwrap_or(255);
    let b = u8::from_str_radix(&hex[4..6], 16).unwrap_or(255);
    Color::from_rgba8(r, g, b, (alpha.clamp(0.0, 1.0) * 255.0).round() as u8)
}

fn c_rgba(r: u8, g: u8, b: u8, a: f64) -> Color {
    Color::from_rgba8(r, g, b, (a.clamp(0.0, 1.0) * 255.0).round() as u8)
}

fn stop(offset: f32, color: Color) -> ColorStop {
    ColorStop { offset, color: color.into() }
}

fn grad_linear(p0: Point, p1: Point, stops: &[ColorStop]) -> Brush {
    Brush::Gradient(Gradient::new_linear(p0, p1).with_stops(stops).with_extend(Extend::Pad))
}

fn grad_radial(center: Point, radius: f32, stops: &[ColorStop]) -> Brush {
    Brush::Gradient(Gradient::new_radial(center, radius).with_stops(stops).with_extend(Extend::Pad))
}

fn clamp01(x: f64) -> f64 { x.clamp(0.0, 1.0) }
fn range(t: f64, a: f64, b: f64) -> f64 {
    if b <= a { return 1.0; }
    clamp01((t - a) / (b - a))
}
fn ease_out_cubic(x: f64) -> f64 {
    let k = 1.0 - clamp01(x);
    1.0 - k * k * k
}
fn ease_in_out_cubic(x: f64) -> f64 {
    let x = clamp01(x);
    if x < 0.5 { 4.0 * x * x * x } else { 1.0 - (-2.0 * x + 2.0).powi(3) / 2.0 }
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
        let raw = std::fs::read(path).unwrap_or_else(|e| panic!("font read failed {}: {e}", path.display()));
        let arc = Arc::new(raw);
        let blob = Blob::new(Arc::clone(&arc) as Arc<dyn AsRef<[u8]> + Send + Sync>);
        Self { data: FontData::new(blob, 0), bytes: arc }
    }

    fn layout(&self, text: &str, size: f32) -> (Vec<Glyph>, f64) {
        let font = skrifa::FontRef::from_index(self.bytes.as_slice(), 0).expect("valid TTF");
        let charmap = font.charmap();
        let gm = font.glyph_metrics(SkrifaSize::new(size), LocationRef::default());
        let mut pen_x = 0.0_f64;
        let mut out = Vec::with_capacity(text.len());
        for ch in text.chars() {
            if let Some(gid) = charmap.map(ch) {
                let adv = gm.advance_width(gid).unwrap_or(size * 0.5) as f64;
                out.push(Glyph { id: gid.to_u32(), x: pen_x as f32, y: 0.0 });
                pen_x += adv;
            }
        }
        (out, pen_x)
    }
}

struct Fonts {
    reg: FontFace,
    bold: FontFace,
    mono: FontFace,
}

impl Fonts {
    fn pick(&self, name: &str) -> &FontFace {
        match name {
            "bold" => &self.bold,
            "mono" => &self.mono,
            _ => &self.reg,
        }
    }
}

fn draw_text(scene: &mut Scene, font: &FontFace, text: &str, size: f32, x: f64, y_base: f64, brush: &Brush, centered: bool) {
    let (glyphs, w) = font.layout(text, size);
    let ox = if centered { x - w * 0.5 } else { x };
    scene
        .draw_glyphs(&font.data)
        .font_size(size)
        .transform(Affine::translate((ox, y_base)))
        .brush(brush)
        .draw(Fill::NonZero, glyphs.into_iter());
}

fn draw_text_s(scene: &mut Scene, font: &FontFace, text: &str, size: f32, x: f64, y_base: f64, color: Color, centered: bool) {
    draw_text(scene, font, text, size, x, y_base, &Brush::Solid(color), centered);
}

fn arc_path(cx: f64, cy: f64, r: f64, start: f64, sweep: f64, segs: usize) -> BezPath {
    let mut p = BezPath::new();
    for i in 0..=segs {
        let a = start + sweep * (i as f64 / segs as f64);
        let pt = Point::new(cx + a.cos() * r, cy + a.sin() * r);
        if i == 0 { p.move_to(pt); } else { p.line_to(pt); }
    }
    p
}

// =============================================================================
// Built-in Safe-Zone & Schema Linter (--lint)
// =============================================================================

fn lint_scene(doc: &SceneDoc, fonts: &Fonts) -> usize {
    let mut warnings = 0_usize;
    let sz = &doc.meta.safe_zone;
    let max_x = doc.meta.width as f64 - sz.right;
    let max_y = doc.meta.height as f64 - sz.bottom;

    if doc.meta.width != 1080 || doc.meta.height != 1920 {
        println!("[LINT WARN] non-standard resolution {}x{} (canary expects 1080x1920)", doc.meta.width, doc.meta.height);
        warnings += 1;
    }
    for beat in &doc.beats {
        if beat.end <= beat.start {
            println!("[LINT ERR ] beat '{}' has invalid time range {}..{}", beat.id, beat.start, beat.end);
            warnings += 1;
        }
        for layer in &beat.layers {
            match layer {
                Layer::FlexStack { x, y, width, height, children, .. } => {
                    if *x < sz.left || *x + *width > max_x {
                        println!("[LINT WARN] beat '{}' flex_stack x={:.0}..{:.0} crosses horizontal safe zone ({:.0}..{:.0})", beat.id, x, x + width, sz.left, max_x);
                        warnings += 1;
                    }
                    if *y < sz.top || *y + *height > max_y {
                        println!("[LINT WARN] beat '{}' flex_stack y={:.0}..{:.0} crosses vertical safe zone ({:.0}..{:.0})", beat.id, y, y + height, sz.top, max_y);
                        warnings += 1;
                    }
                    for item in children {
                        if let FlexItem::Text { content, font, size, .. } = item {
                            let (_, tw) = fonts.pick(font).layout(content, *size);
                            if tw > *width {
                                println!("[LINT WARN] beat '{}' text '{}' measures {:.0}px > flex_stack width {:.0}px", beat.id, content, tw, width);
                                warnings += 1;
                            }
                        }
                    }
                }
                Layer::HeroCard { x, y, width, height, .. } | Layer::MetricCard { x, y, width, height, .. } => {
                    if *x < sz.left || *x + *width > max_x || *y < sz.top || *y + *height > max_y {
                        println!("[LINT WARN] beat '{}' card crosses Reels safe zone", beat.id);
                        warnings += 1;
                    }
                }
                Layer::Pipeline { nodes, .. } => {
                    for n in nodes {
                        if n.x - 108.0 < sz.left || n.x + 108.0 > max_x {
                            println!("[LINT WARN] beat '{}' pipeline node '{}' near safe edge (x={:.0})", beat.id, n.title, n.x);
                            warnings += 1;
                        }
                    }
                }
                _ => {}
            }
        }
    }
    if warnings == 0 {
        println!("[LINT OK  ] '{}' passed all 9:16 safe-zone & text-measure checks ({} beats)", doc.meta.title, doc.beats.len());
    }
    warnings
}

// =============================================================================
// Taffy Flexbox Auto-Layout + GPU Vector Renderer
// =============================================================================

fn render_flex_stack(
    scene: &mut Scene,
    fonts: &Fonts,
    x: f64,
    y: f64,
    width: f64,
    height: f64,
    direction: &str,
    align: &str,
    justify: &str,
    gap: f64,
    children: &[FlexItem],
    lt: f64,
    op: f64,
) {
    let mut tree: TaffyTree<()> = TaffyTree::new();
    let mut child_nodes = Vec::with_capacity(children.len());

    // Measure every child natively with skrifa so Taffy computes exact Flexbox positions!
    for item in children {
        let (cw, ch) = match item {
            FlexItem::Text { content, font, size, line_height, .. }
            | FlexItem::GradientText { content, font, size, line_height, .. } => {
                let (_, tw) = fonts.pick(font).layout(content, *size);
                (tw as f32, *size * *line_height)
            }
            FlexItem::Badge { content, font, size, padding_x, padding_y, .. } => {
                let (_, tw) = fonts.pick(font).layout(content, *size);
                ((tw + *padding_x * 2.0) as f32, *size + (*padding_y as f32) * 2.0)
            }
        };
        let node = tree
            .new_leaf(Style {
                size: Size {
                    width: Dimension::length(cw),
                    height: Dimension::length(ch),
                },
                ..Default::default()
            })
            .expect("taffy leaf");
        child_nodes.push(node);
    }

    let flex_dir = if direction == "row" { FlexDirection::Row } else { FlexDirection::Column };
    let align_items = match align {
        "start" => AlignItems::FLEX_START,
        "end" => AlignItems::FLEX_END,
        _ => AlignItems::CENTER,
    };
    let justify_content = match justify {
        "start" => JustifyContent::FLEX_START,
        "end" => JustifyContent::FLEX_END,
        "space_between" => JustifyContent::SPACE_BETWEEN,
        _ => JustifyContent::CENTER,
    };

    let root = tree
        .new_with_children(
            Style {
                display: Display::Flex,
                flex_direction: flex_dir,
                align_items,
                justify_content,
                gap: Size {
                    width: LengthPercentage::length(gap as f32),
                    height: LengthPercentage::length(gap as f32),
                },
                size: Size {
                    width: Dimension::length(width as f32),
                    height: Dimension::length(height as f32),
                },
                ..Default::default()
            },
            &child_nodes,
        )
        .expect("taffy root");

    tree.compute_layout(
        root,
        Size {
            width: AvailableSpace::Definite(width as f32),
            height: AvailableSpace::Definite(height as f32),
        },
    )
    .expect("taffy layout");

    for (i, item) in children.iter().enumerate() {
        let l = tree.layout(child_nodes[i]).expect("node layout");
        let lx = x + l.location.x as f64;
        let ly = y + l.location.y as f64;
        let lw = l.size.width as f64;
        let lh = l.size.height as f64;
        let cx = lx + lw * 0.5;

        match item {
            FlexItem::Text { content, font, size, color, .. } => {
                let baseline = ly + lh * 0.5 + (*size as f64) * 0.34;
                draw_text_s(scene, fonts.pick(font), content, *size, cx, baseline, parse_hex(color, op), true);
            }
            FlexItem::GradientText { content, font, size, colors, .. } => {
                let baseline = ly + lh * 0.5 + (*size as f64) * 0.34;
                let stops: Vec<ColorStop> = colors
                    .iter()
                    .enumerate()
                    .map(|(k, c)| stop(k as f32 / (colors.len().max(2) - 1) as f32, parse_hex(c, op)))
                    .collect();
                let brush = grad_linear(Point::new(lx, ly), Point::new(lx + lw, ly + lh), &stops);
                draw_text(scene, fonts.pick(font), content, *size, cx, baseline, &brush, true);
            }
            FlexItem::Badge {
                content, font, size, color, bg, bg_alpha, border, border_alpha, radius, enter_start, enter_end, ..
            } => {
                let e = if *enter_end > *enter_start {
                    ease_out_cubic(range(lt, *enter_start, *enter_end))
                } else {
                    1.0
                };
                let b_op = op * e;
                let y_off = (1.0 - e) * 14.0;
                let rr = RoundedRect::new(lx, ly + y_off, lx + lw, ly + lh + y_off, *radius);
                scene.fill(Fill::NonZero, Affine::IDENTITY, parse_hex(bg, bg_alpha * b_op), None, &rr);
                scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, parse_hex(border, border_alpha * b_op), None, &rr);
                let baseline = ly + y_off + lh * 0.5 + (*size as f64) * 0.34;
                draw_text_s(scene, fonts.pick(font), content, *size, cx, baseline, parse_hex(color, b_op), true);
            }
        }
    }
}

fn draw_robot(scene: &mut Scene, cx: f64, cy: f64, lt: f64, op: f64) {
    // Ground glow shadow
    scene.draw_blurred_rounded_rect(
        Affine::IDENTITY,
        KRect::new(cx - 125.0, cy + 252.0, cx + 125.0, cy + 278.0),
        c_rgba(56, 189, 248, 0.25 * op),
        16.0,
        18.0,
    );

    // Legs & feet
    for lx in [cx - 42.0, cx + 42.0] {
        let leg = RoundedRect::new(lx - 19.0, cy + 128.0, lx + 19.0, cy + 236.0, 16.0);
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(30, 41, 59, op), None, &leg);
        scene.stroke(&Stroke::new(3.0), Affine::IDENTITY, c_rgba(56, 189, 248, 0.72 * op), None, &leg);
        let foot = RoundedRect::new(lx - 28.0, cy + 226.0, lx + 28.0, cy + 258.0, 14.0);
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(51, 65, 85, op), None, &foot);
        scene.stroke(&Stroke::new(3.0), Affine::IDENTITY, c_rgba(52, 211, 153, 0.78 * op), None, &foot);
    }

    // Left resting arm
    let la = 0.22 + 0.06 * (lt * 3.2).sin();
    let l_tf = Affine::rotate_about(la, Point::new(cx - 98.0, cy - 12.0));
    let l_arm = RoundedRect::new(cx - 116.0, cy - 12.0, cx - 80.0, cy + 112.0, 18.0);
    scene.fill(Fill::NonZero, l_tf, c_rgba(30, 41, 59, op), None, &l_arm);
    scene.stroke(&Stroke::new(3.5), l_tf, c_rgba(56, 189, 248, 0.85 * op), None, &l_arm);

    // Right WAVING arm (positive rotate swings UP+RIGHT in Y-down!)
    let sh = Point::new(cx + 96.0, cy - 14.0);
    let sh_tf = Affine::translate((sh.x, sh.y)) * Affine::rotate(1.02 + 0.24 * (lt * 8.2).sin());
    let upper = RoundedRect::new(-18.0, -108.0, 18.0, 14.0, 18.0);
    scene.fill(Fill::NonZero, sh_tf, c_rgba(30, 41, 59, op), None, &upper);
    scene.stroke(&Stroke::new(3.5), sh_tf, c_rgba(167, 139, 250, 0.95 * op), None, &upper);
    let elb_tf = sh_tf * Affine::translate((0.0, -96.0)) * Affine::rotate(-0.35 + 0.42 * (lt * 8.2 - 0.55).sin());
    let fore = RoundedRect::new(-16.0, -92.0, 16.0, 14.0, 16.0);
    scene.fill(Fill::NonZero, elb_tf, c_rgba(30, 41, 59, op), None, &fore);
    scene.stroke(&Stroke::new(3.5), elb_tf, c_rgba(52, 211, 153, 0.95 * op), None, &fore);
    scene.fill(Fill::NonZero, elb_tf, c_rgba(56, 189, 248, 0.30 * op), None, &Circle::new((0.0, -98.0), 34.0));
    scene.fill(Fill::NonZero, elb_tf, c_rgba(52, 211, 153, op), None, &Circle::new((0.0, -98.0), 21.0));
    let w_arc = arc_path(0.0, -98.0, 48.0, -PI * 0.85, PI * 0.55, 22);
    scene.stroke(&Stroke::new(3.5).with_caps(Cap::Round), elb_tf, c_rgba(56, 189, 248, (0.4 + 0.4 * (lt * 8.2).sin().abs()) * op), None, &w_arc);

    // Torso
    let torso_r = KRect::new(cx - 88.0, cy - 52.0, cx + 88.0, cy + 132.0);
    scene.draw_blurred_rounded_rect(Affine::IDENTITY, torso_r, c_rgba(0, 0, 0, 0.45 * op), 32.0, 18.0);
    let torso = RoundedRect::from_rect(torso_r, 32.0);
    let tg = grad_linear(Point::new(cx - 88.0, cy - 52.0), Point::new(cx + 88.0, cy + 132.0), &[stop(0.0, c_rgba(30, 41, 59, op)), stop(1.0, c_rgba(15, 23, 42, op))]);
    scene.fill(Fill::NonZero, Affine::IDENTITY, &tg, None, &torso);
    scene.stroke(&Stroke::new(4.0), Affine::IDENTITY, c_rgba(56, 189, 248, 0.90 * op), None, &torso);

    // Pulsing chest core
    let cr = 22.0 + 4.5 * (lt * 6.0).sin();
    scene.draw_blurred_rounded_rect(Affine::IDENTITY, KRect::new(cx - 28.0, cy + 10.0, cx + 28.0, cy + 66.0), c_rgba(56, 189, 248, 0.45 * op), 28.0, 18.0);
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(56, 189, 248, op), None, &Circle::new((cx, cy + 38.0), cr));
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(224, 242, 254, op), None, &Circle::new((cx, cy + 38.0), cr * 0.48));

    // Antenna + Head + Blinking Eyes
    scene.stroke(&Stroke::new(5.0).with_caps(Cap::Round), Affine::IDENTITY, c_rgba(148, 163, 184, op), None, &Line::new((cx, cy - 208.0), (cx, cy - 266.0)));
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(167, 139, 250, 0.35 * op), None, &Circle::new((cx, cy - 274.0), 26.0));
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(167, 139, 250, op), None, &Circle::new((cx, cy - 274.0), 13.0));
    let head = RoundedRect::new(cx - 88.0, cy - 210.0, cx + 88.0, cy - 72.0, 34.0);
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, op), None, &head);
    scene.stroke(&Stroke::new(4.0), Affine::IDENTITY, c_rgba(167, 139, 250, 0.90 * op), None, &head);
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(8, 14, 28, op), None, &RoundedRect::new(cx - 66.0, cy - 186.0, cx + 66.0, cy - 102.0, 22.0));
    let blink = if (0.72..0.86).contains(&lt) || (1.82..1.96).contains(&lt) { 0.14 } else { 1.0 };
    for ex in [cx - 30.0, cx + 30.0] {
        let eh = 14.0 * blink;
        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(52, 211, 153, op), None, &RoundedRect::new(ex - 13.0, cy - 150.0 - eh, ex + 13.0, cy - 150.0 + eh, 12.0));
    }
    scene.stroke(&Stroke::new(4.0).with_caps(Cap::Round), Affine::IDENTITY, c_rgba(56, 189, 248, op), None, &arc_path(cx, cy - 126.0, 18.0, PI * 0.18, PI * 0.64, 20));
}

fn build_frame(scene: &mut Scene, doc: &SceneDoc, fonts: &Fonts, frame: usize, total_frames: usize) {
    scene.reset();
    let t = frame as f64 / doc.meta.fps;
    let w = doc.meta.width as f64;
    let h = doc.meta.height as f64;

    // Background gradient
    let bg = grad_linear(
        Point::new(0.0, 0.0),
        Point::new(w, h),
        &[
            stop(0.0, parse_hex(&doc.meta.background.top, 1.0)),
            stop(0.52, parse_hex(&doc.meta.background.mid, 1.0)),
            stop(1.0, parse_hex(&doc.meta.background.bottom, 1.0)),
        ],
    );
    scene.fill(Fill::NonZero, Affine::IDENTITY, &bg, None, &KRect::new(0.0, 0.0, w, h));

    // Ambient orbs
    for orb in &doc.ambient.orbs {
        let ox = orb.x + (t * orb.speed).sin() * orb.drift_x;
        let oy = orb.y + (t * orb.speed * 0.78).cos() * orb.drift_y;
        let g = grad_radial(
            Point::new(ox, oy),
            orb.radius as f32,
            &[
                stop(0.0, parse_hex(&orb.color, orb.alpha)),
                stop(0.6, parse_hex(&orb.color, orb.alpha * 0.22)),
                stop(1.0, parse_hex(&orb.color, 0.0)),
            ],
        );
        scene.fill(Fill::NonZero, Affine::IDENTITY, &g, None, &Circle::new((ox, oy), orb.radius));
    }

    // Subtle precision grid
    if doc.ambient.grid_step > 0 && doc.ambient.grid_alpha > 0.0 {
        let gs = doc.ambient.grid_step;
        let gc = c_rgba(148, 163, 184, doc.ambient.grid_alpha);
        let st = Stroke::new(1.0);
        for gx in (gs..doc.meta.width as usize).step_by(gs) {
            scene.stroke(&st, Affine::IDENTITY, gc, None, &Line::new((gx as f64, 0.0), (gx as f64, h)));
        }
        for gy in (gs..doc.meta.height as usize).step_by(gs) {
            scene.stroke(&st, Affine::IDENTITY, gc, None, &Line::new((0.0, gy as f64), (w, gy as f64)));
        }
    }

    // Deterministic particles
    let seed_off = (doc.ambient.seed % 1000) as f64 * 0.13;
    for i in 0..doc.ambient.particle_count {
        let fi = i as f64 + seed_off;
        let px = ((fi * 173.13 + (t * (0.4 + (fi % 5.0) * 0.1) + fi).sin() * 28.0) % (w - 80.0)) + 40.0;
        let py = (fi * 297.7 - t * (32.0 + (fi % 4.0) * 14.0)).rem_euclid(h);
        let r = 2.0 + (fi % 3.0) * 1.4;
        let col = match i % 3 {
            0 => parse_hex(&doc.meta.hud.accent, 0.28),
            1 => parse_hex(&doc.meta.hud.accent2, 0.26),
            _ => parse_hex(&doc.meta.hud.mint, 0.24),
        };
        scene.fill(Fill::NonZero, Affine::IDENTITY, col, None, &Circle::new((px, py), r));
    }

    // Persistent Safe-Zone HUD
    let beat_idx = doc.beats.iter().position(|b| t >= b.start && t < b.end).unwrap_or(doc.beats.len() - 1) + 1;
    let total_beats = doc.beats.len();
    scene.fill(Fill::NonZero, Affine::IDENTITY, parse_hex(&doc.meta.hud.mint, 1.0), None, &Circle::new((98.0, 138.0), 7.0));
    draw_text_s(scene, &fonts.mono, &doc.meta.hud.label, 24.0, 118.0, 146.0, c_rgba(148, 163, 184, 1.0), false);
    let chip_txt = format!("BEAT {beat_idx}/{total_beats} · {t:.2}s");
    let chip_r = RoundedRect::new(728.0, 114.0, 990.0, 162.0, 24.0);
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, 0.85), None, &chip_r);
    scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, parse_hex(&doc.meta.hud.accent, 0.60), None, &chip_r);
    draw_text_s(scene, &fonts.mono, &chip_txt, 22.0, 859.0, 145.0, parse_hex(&doc.meta.hud.accent, 1.0), true);

    // Bottom Progress Bar
    let by = h - 220.0;
    let bw = w - 180.0;
    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(148, 163, 184, 0.22), None, &RoundedRect::new(90.0, by, 90.0 + bw, by + 8.0, 4.0));
    let pw = (bw * (frame as f64 / (total_frames - 1).max(1) as f64)).max(8.0);
    let pg = grad_linear(Point::new(90.0, by), Point::new(90.0 + pw, by), &[stop(0.0, parse_hex(&doc.meta.hud.accent, 1.0)), stop(1.0, parse_hex(&doc.meta.hud.accent2, 1.0))]);
    scene.fill(Fill::NonZero, Affine::IDENTITY, &pg, None, &RoundedRect::new(90.0, by, 90.0 + pw, by + 8.0, 4.0));
    draw_text_s(scene, &fonts.mono, &doc.meta.hud.engine_tag, 22.0, 90.0, by + 42.0, c_rgba(100, 116, 139, 1.0), false);
    let ftxt = format!("FRAME {:03} / {total_frames}", frame + 1);
    let (_, fw) = fonts.mono.layout(&ftxt, 22.0);
    draw_text_s(scene, &fonts.mono, &ftxt, 22.0, 990.0 - fw, by + 42.0, c_rgba(100, 116, 139, 1.0), false);

    // Active Beats (declarative!)
    for beat in &doc.beats {
        if t < beat.start || t > beat.end {
            continue;
        }
        let lt = t - beat.start;
        let fi = if beat.fade_in > 0.0 { ease_out_cubic(range(lt, 0.0, beat.fade_in)) } else { 1.0 };
        let fo = if beat.fade_out > 0.0 { 1.0 - range(t, beat.end - beat.fade_out, beat.end) } else { 1.0 };
        let op = fi * fo;

        for layer in &beat.layers {
            match layer {
                Layer::OrbitalRings { cx, cy, r1, r2, color1, color2, glow } => {
                    let pop = ease_out_back(range(lt, 0.0, 0.55)).max(0.01);
                    scene.draw_blurred_rounded_rect(
                        Affine::IDENTITY,
                        KRect::new(cx - 260.0, cy - 260.0, cx + 260.0, cy + 260.0),
                        parse_hex(color1, glow * op),
                        260.0,
                        60.0,
                    );
                    let rr1 = r1 * pop;
                    let rr2 = r2 * pop;
                    scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, parse_hex(color1, 0.22 * op), None, &Circle::new((*cx, *cy), rr1));
                    scene.stroke(&Stroke::new(1.5), Affine::IDENTITY, parse_hex(color2, 0.18 * op), None, &Circle::new((*cx, *cy), rr2));
                    let a1 = lt * 1.4 - 0.6;
                    scene.stroke(&Stroke::new(6.0).with_caps(Cap::Round), Affine::IDENTITY, parse_hex(color1, 0.92 * op), None, &arc_path(*cx, *cy, rr1, a1, PI * 0.72, 64));
                    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(240, 249, 255, op), None, &Circle::new((cx + (a1 + PI * 0.72).cos() * rr1, cy + (a1 + PI * 0.72).sin() * rr1), 9.0));
                    let a2 = -lt * 1.15 + 2.2;
                    scene.stroke(&Stroke::new(4.5).with_caps(Cap::Round), Affine::IDENTITY, parse_hex(color2, 0.86 * op), None, &arc_path(*cx, *cy, rr2, a2, PI * 0.55, 56));
                    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(233, 213, 255, op), None, &Circle::new((cx + (a2 + PI * 0.55).cos() * rr2, cy + (a2 + PI * 0.55).sin() * rr2), 7.0));
                }
                Layer::FlexStack { x, y, width, height, direction, align, justify, gap, children } => {
                    render_flex_stack(scene, fonts, *x, *y, *width, *height, direction, align, justify, *gap, children, lt, op);
                }
                Layer::RobotMascot { cx, cy, enter_from_x } => {
                    let ex = enter_from_x * (1.0 - ease_out_back(range(lt, 0.0, 0.52)));
                    let breath = (lt * 3.2).sin() * 6.0;
                    draw_robot(scene, cx + ex, cy + breath, lt, op);
                }
                Layer::Pipeline { y, nodes } => {
                    for i in 0..nodes.len().saturating_sub(1) {
                        let x0 = nodes[i].x + 108.0;
                        let x1 = nodes[i + 1].x - 108.0;
                        let ck = ease_in_out_cubic(range(lt, 0.25 + i as f64 * 0.26, 0.88 + i as f64 * 0.26));
                        scene.stroke(&Stroke::new(4.0).with_caps(Cap::Round), Affine::IDENTITY, c_rgba(148, 163, 184, 0.25 * op), None, &Line::new((x0, *y), (x1, *y)));
                        if ck > 0.01 {
                            scene.stroke(&Stroke::new(4.5).with_caps(Cap::Round), Affine::IDENTITY, parse_hex(&doc.meta.hud.accent, 0.92 * op), None, &Line::new((x0, *y), (x0 + (x1 - x0) * ck, *y)));
                        }
                        let flow = (lt * 0.95 + i as f64 * 0.4).fract();
                        let dx = x0 + (x1 - x0) * flow;
                        scene.fill(Fill::NonZero, Affine::IDENTITY, parse_hex(&doc.meta.hud.accent, 0.35 * op), None, &Circle::new((dx, *y), 15.0));
                        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(224, 242, 254, op), None, &Circle::new((dx, *y), 6.5));
                    }
                    for (i, n) in nodes.iter().enumerate() {
                        let nk = ease_out_back(range(lt, 0.06 + i as f64 * 0.14, 0.54 + i as f64 * 0.14)).max(0.01);
                        let nr = KRect::new(n.x - 108.0 * nk, y - 76.0 * nk, n.x + 108.0 * nk, y + 76.0 * nk);
                        scene.draw_blurred_rounded_rect(Affine::IDENTITY, nr, c_rgba(0, 0, 0, 0.38 * op), 22.0, 14.0);
                        let rr = RoundedRect::from_rect(nr, 22.0);
                        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, 0.92 * op), None, &rr);
                        scene.stroke(&Stroke::new(3.0), Affine::IDENTITY, parse_hex(&n.color, op), None, &rr);
                        if nk > 0.45 {
                            draw_text_s(scene, &fonts.bold, &n.title, 34.0, n.x, y - 4.0, c_rgba(248, 250, 252, op), true);
                            draw_text_s(scene, &fonts.mono, &n.sub, 19.0, n.x, y + 34.0, c_rgba(148, 163, 184, op), true);
                        }
                    }
                }
                Layer::MetricCard { x, y, width, height, kicker, target, caption, bars } => {
                    let cr = KRect::new(*x, *y, x + width, y + height);
                    scene.draw_blurred_rounded_rect(Affine::IDENTITY, cr, c_rgba(0, 0, 0, 0.45 * op), 28.0, 22.0);
                    let card = RoundedRect::from_rect(cr, 28.0);
                    scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, 0.90 * op), None, &card);
                    scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, parse_hex(&doc.meta.hud.accent, 0.35 * op), None, &card);
                    draw_text_s(scene, &fonts.mono, kicker, 24.0, x + 46.0, y + 56.0, c_rgba(148, 163, 184, op), false);
                    let num = (target * ease_out_cubic(range(lt, 0.35, 2.15))).round() as i32;
                    let ns = if num >= 1000 { format!("{},{:03}", num / 1000, num % 1000) } else { format!("{num}") };
                    let ng = grad_linear(Point::new(x + 46.0, y + 78.0), Point::new(x + 340.0, y + 188.0), &[stop(0.0, parse_hex(&doc.meta.hud.accent, op)), stop(1.0, parse_hex(&doc.meta.hud.mint, op))]);
                    draw_text(scene, &fonts.bold, &ns, 98.0, x + 46.0, y + 166.0, &ng, false);
                    draw_text_s(scene, &fonts.reg, caption, 27.0, x + 46.0, y + 218.0, c_rgba(203, 213, 225, op), false);

                    for (i, b) in bars.iter().enumerate() {
                        let bx = x + width - 64.0 - ((bars.len() - 1 - i) as f64) * 78.0 - 40.0;
                        let bk = ease_out_back(range(lt, 0.62 + i as f64 * 0.14, 1.28 + i as f64 * 0.14));
                        let bh = (b.height * bk).max(10.0);
                        let br = RoundedRect::new(bx - 24.0, y + height - 36.0 - bh, bx + 24.0, y + height - 36.0, 12.0);
                        let bg = grad_linear(Point::new(bx, y + height - 36.0 - bh), Point::new(bx, y + height - 36.0), &[stop(0.0, parse_hex(&b.color, op)), stop(1.0, c_rgba(30, 41, 59, 0.85 * op))]);
                        scene.fill(Fill::NonZero, Affine::IDENTITY, &bg, None, &br);
                    }
                }
                Layer::HeroCard { x, y, width, height, lift, sheen, kicker, title, subtitle, chips, footer } => {
                    let ly = y + (1.0 - ease_out_cubic(range(lt, 0.0, 0.65))) * lift;
                    for (dx, dy, a, col) in [(38.0, 42.0, 0.34, &doc.meta.hud.mint), (19.0, 21.0, 0.54, &doc.meta.hud.accent2)] {
                        let br = RoundedRect::new(x + dx, ly + dy, x + width + dx, ly + height + dy, 36.0);
                        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(15, 23, 42, a * op), None, &br);
                        scene.stroke(&Stroke::new(2.0), Affine::IDENTITY, parse_hex(col, 0.42 * op), None, &br);
                    }
                    let fr = KRect::new(*x, ly, x + width, ly + height);
                    scene.draw_blurred_rounded_rect(Affine::IDENTITY, fr, c_rgba(0, 0, 0, 0.52 * op), 36.0, 28.0);
                    let card = RoundedRect::from_rect(fr, 36.0);
                    let cg = grad_linear(Point::new(*x, ly), Point::new(x + width, ly + height), &[stop(0.0, c_rgba(18, 28, 54, 0.96 * op)), stop(1.0, c_rgba(10, 16, 34, 0.96 * op))]);
                    scene.fill(Fill::NonZero, Affine::IDENTITY, &cg, None, &card);

                    if *sheen {
                        let sx = x - 80.0 + ((lt * 460.0) % (width + 260.0));
                        scene.push_clip_layer(Fill::NonZero, Affine::IDENTITY, &card);
                        let mut p = BezPath::new();
                        p.move_to(Point::new(sx, ly));
                        p.line_to(Point::new(sx + 135.0, ly));
                        p.line_to(Point::new(sx - 65.0, ly + height));
                        p.line_to(Point::new(sx - 200.0, ly + height));
                        p.close_path();
                        scene.fill(Fill::NonZero, Affine::IDENTITY, c_rgba(255, 255, 255, 0.055 * op), None, &p);
                        scene.pop_layer();
                    }

                    let rim = grad_linear(Point::new(*x, ly), Point::new(x + width, ly + height), &[stop(0.0, parse_hex(&doc.meta.hud.accent, 0.90 * op)), stop(0.5, parse_hex(&doc.meta.hud.accent2, 0.75 * op)), stop(1.0, parse_hex(&doc.meta.hud.mint, 0.85 * op))]);
                    scene.stroke(&Stroke::new(3.0), Affine::IDENTITY, &rim, None, &card);

                    let cx = x + width * 0.5;
                    let cy = ly + height * 0.5;
                    draw_text_s(scene, &fonts.mono, kicker, 24.0, cx, cy - 154.0, parse_hex(&doc.meta.hud.mint, op), true);
                    let tg = grad_linear(Point::new(cx - 240.0, cy - 90.0), Point::new(cx + 240.0, cy), &[stop(0.0, c_rgba(248, 250, 252, op)), stop(1.0, parse_hex(&doc.meta.hud.accent, op))]);
                    draw_text(scene, &fonts.bold, title, 92.0, cx, cy - 52.0, &tg, true);
                    draw_text_s(scene, &fonts.reg, subtitle, 30.0, cx, cy + 16.0, c_rgba(148, 163, 184, op), true);

                    // Taffy-laid-out horizontal chip row!
                    if !chips.is_empty() {
                        let chip_items: Vec<FlexItem> = chips
                            .iter()
                            .map(|c| FlexItem::Badge {
                                content: c.label.clone(),
                                font: "mono".into(),
                                size: 21.0,
                                color: c.color.clone(),
                                bg: c.color.clone(),
                                bg_alpha: 0.14,
                                border: c.color.clone(),
                                border_alpha: 0.48,
                                padding_x: 22.0,
                                padding_y: 12.0,
                                radius: 14.0,
                                enter_start: 0.0,
                                enter_end: 0.0,
                            })
                            .collect();
                        render_flex_stack(scene, fonts, *x + 40.0, cy + 62.0, width - 80.0, 62.0, "row", "center", "center", 16.0, &chip_items, lt, op);
                    }
                    if !footer.is_empty() {
                        draw_text_s(scene, &fonts.mono, footer, 21.0, cx, cy + 178.0, c_rgba(100, 116, 139, op), true);
                    }
                }
            }
        }
    }
}

// =============================================================================
// CLI Runner: --scene, --out, --audio, --lint
// =============================================================================

fn arg_val(args: &[String], flag: &str) -> Option<String> {
    args.iter().position(|a| a == flag).and_then(|i| args.get(i + 1).cloned())
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let skill_root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..");
    let scene_path = arg_val(&args, "--scene")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("scene.json"));
    let out_mp4 = arg_val(&args, "--out")
        .map(PathBuf::from)
        .unwrap_or_else(|| skill_root.join("out/vello-dsl-video.mp4"));
    let audio_path = arg_val(&args, "--audio")
        .map(PathBuf::from)
        .unwrap_or_else(|| skill_root.join("out/audio.wav"));
    let lint_only = args.iter().any(|a| a == "--lint");

    let t_start = Instant::now();
    let json_text = std::fs::read_to_string(&scene_path)
        .unwrap_or_else(|e| panic!("failed to read {}: {e}", scene_path.display()));
    let doc: SceneDoc = serde_json::from_str(&json_text)
        .unwrap_or_else(|e| panic!("invalid JSON scene {}: {e}", scene_path.display()));

    let fonts = Fonts {
        reg: FontFace::load(Path::new(r"C:\Windows\Fonts\Inter-Regular-slnt=0.ttf")),
        bold: FontFace::load(Path::new(r"C:\Windows\Fonts\Inter-Bold-slnt=0.ttf")),
        mono: FontFace::load(Path::new(r"C:\Windows\Fonts\CascadiaMono.ttf")),
    };

    let _warns = lint_scene(&doc, &fonts);
    if lint_only {
        return;
    }

    let width = doc.meta.width;
    let height = doc.meta.height;
    let total_frames = (doc.meta.duration_s * doc.meta.fps).round() as usize;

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
    println!("GPU: {} ({:?})", adapter.get_info().name, adapter.get_info().backend);

    let (device, queue) = adapter
        .request_device(&wgpu::DeviceDescriptor {
            label: Some("vello-dsl-device"),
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
        label: Some("vello-dsl-target"),
        size: wgpu::Extent3d { width, height, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Rgba8Unorm,
        usage: wgpu::TextureUsages::STORAGE_BINDING | wgpu::TextureUsages::COPY_SRC,
        view_formats: &[],
    });
    let view = texture.create_view(&wgpu::TextureViewDescriptor::default());

    let unpadded_bpr = width * 4;
    let align = wgpu::COPY_BYTES_PER_ROW_ALIGNMENT;
    let bytes_per_row = unpadded_bpr.div_ceil(align) * align;
    let buf_size = (bytes_per_row * height) as u64;
    let mut row_buf = vec![0u8; (unpadded_bpr * height) as usize];
    let staging = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("vello-dsl-readback"),
        size: buf_size,
        usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
        mapped_at_creation: false,
    });

    let mut ffmpeg = Command::new("ffmpeg")
        .args([
            "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgba",
            "-s", &format!("{width}x{height}"),
            "-r", &format!("{}", doc.meta.fps.round() as u32),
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
        .expect("ffmpeg spawn failed");
    let mut stdin = ffmpeg.stdin.take().expect("ffmpeg stdin");

    let mut scene = Scene::new();
    let init_s = t_start.elapsed().as_secs_f64();
    let mut gpu_s = 0.0_f64;
    let mut pipe_s = 0.0_f64;

    for frame in 0..total_frames {
        let g0 = Instant::now();
        build_frame(&mut scene, &doc, &fonts, frame, total_frames);
        renderer
            .render_to_texture(
                &device,
                &queue,
                &scene,
                &view,
                &RenderParams {
                    base_color: parse_hex(&doc.meta.background.top, 1.0),
                    width,
                    height,
                    antialiasing_method: AaConfig::Area,
                },
            )
            .expect("render_to_texture failed");

        let mut enc = device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("copy") });
        enc.copy_texture_to_buffer(
            texture.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &staging,
                layout: wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(bytes_per_row), rows_per_image: Some(height) },
            },
            wgpu::Extent3d { width, height, depth_or_array_layers: 1 },
        );
        queue.submit(Some(enc.finish()));
        let slice = staging.slice(..);
        let (tx, rx) = std::sync::mpsc::channel();
        slice.map_async(wgpu::MapMode::Read, move |res| { let _ = tx.send(res); });
        let _ = device.poll(wgpu::PollType::wait_indefinitely());
        rx.recv().unwrap().unwrap();
        gpu_s += g0.elapsed().as_secs_f64();

        let p0 = Instant::now();
        {
            let data = slice.get_mapped_range().expect("mapped range");
            if bytes_per_row == unpadded_bpr {
                stdin.write_all(&data).expect("pipe write");
            } else {
                for y in 0..height as usize {
                    let src = y * bytes_per_row as usize;
                    let dst = y * unpadded_bpr as usize;
                    row_buf[dst..dst + unpadded_bpr as usize].copy_from_slice(&data[src..src + unpadded_bpr as usize]);
                }
                stdin.write_all(&row_buf).expect("pipe write");
            }
        }
        staging.unmap();
        pipe_s += p0.elapsed().as_secs_f64();
    }

    drop(stdin);
    let status = ffmpeg.wait().expect("ffmpeg wait");
    assert!(status.success(), "ffmpeg exited with {status}");

    let total_s = t_start.elapsed().as_secs_f64();
    println!("DONE: {}", out_mp4.display());
    println!(
        "TIME: total={total_s:.2}s | init={init_s:.2}s | taffy_vello_gpu={gpu_s:.2}s | pipe_write={pipe_s:.2}s | avg_fps={:.1}",
        total_frames as f64 / total_s
    );
}
