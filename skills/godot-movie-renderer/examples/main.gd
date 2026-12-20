extends Node3D

# Sprint 16 Canary Benchmark: Godot 4.8 Movie Maker (3D PBR + ACES Glow + 2D HUD)
# Deterministic frame clock driven strictly by `frame_idx / 30.0` (300 frames = 10.0s).
# Captures true native 1080x1920 RGBA from an offscreen SubViewport (immune to OS
# window-height clamping on 1080p laptop screens!) and pipes raw frames to PNG/FFmpeg
# OR works alongside --fixed-fps 30.

const WIDTH := 1080
const HEIGHT := 1920
const FPS := 30.0
const TOTAL_FRAMES := 300

var frame_idx := 0
var out_dir := ""

# 3D scene nodes
var sub_vp: SubViewport
var world_root: Node3D
var cam: Camera3D
var key_light: DirectionalLight3D
var rim_light: OmniLight3D
var fill_light: OmniLight3D

# Beat 1: 3D glowing torus rings + orbiting crystal shards
var b1_group: Node3D
var ring_a: MeshInstance3D
var ring_b: MeshInstance3D
var ring_c: MeshInstance3D
var shards: Array[MeshInstance3D] = []

# Beat 2: Articulated 3D Robot Mascot (waving outward-right!)
var b2_group: Node3D
var r_shoulder: Node3D
var r_elbow: Node3D
var l_shoulder: Node3D
var eye_l: MeshInstance3D
var eye_r: MeshInstance3D
var chest_core: MeshInstance3D

# Beat 3: 3D pipeline cubes + traveling energy orb + 3 rising 3D bars
var b3_group: Node3D
var p_nodes: Array[MeshInstance3D] = []
var p_edges: Array[MeshInstance3D] = []
var p_orb: MeshInstance3D
var p_bars: Array[MeshInstance3D] = []

# Beat 4: Floating layered 3D metallic glass monolith card
var b4_group: Node3D
var card_main: MeshInstance3D
var card_mid: MeshInstance3D
var card_back: MeshInstance3D
var rim_bars: Array[MeshInstance3D] = []

# Ambient floating spheres
var amb_spheres: Array[MeshInstance3D] = []
var amb_data: Array[Vector4] = []

# 2D crisp HUD layer (inside SubViewport so it's native 1080x1920!)
var hud_layer: CanvasLayer
var font_reg: FontFile
var font_bold: FontFile
var font_mono: FontFile
var hud_ctrl: Control

func _clamp01(x: float) -> float:
	return clampf(x, 0.0, 1.0)

func _rng01(t: float, a: float, b: float) -> float:
	return _clamp01((t - a) / maxf(0.0001, b - a))

func _ease_out_cubic(x: float) -> float:
	var k := 1.0 - _clamp01(x)
	return 1.0 - k * k * k

func _ease_in_out_cubic(x: float) -> float:
	x = _clamp01(x)
	if x < 0.5:
		return 4.0 * x * x * x
	return 1.0 - pow(-2.0 * x + 2.0, 3.0) * 0.5

func _ease_out_back(x: float, s: float = 1.4) -> float:
	var k := _clamp01(x) - 1.0
	return 1.0 + (s + 1.0) * k * k * k + s * k * k

func _mat(col: Color, metal := 0.25, rough := 0.32, em_col := Color.BLACK, em_energy := 0.0, alpha := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(col.r, col.g, col.b, alpha)
	m.metallic = metal
	m.roughness = rough
	if em_energy > 0.0:
		m.emission_enabled = true
		m.emission = em_col
		m.emission_energy_multiplier = em_energy
	if alpha < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return m

func _box(size: Vector3, mat: Material, pos := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	return mi

func _sphere(radius: float, mat: Material, pos := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = radius
	sm.height = radius * 2.0
	sm.radial_segments = 28
	sm.rings = 14
	mi.mesh = sm
	mi.material_override = mat
	mi.position = pos
	return mi

func _torus(inner: float, outer: float, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = inner
	tm.outer_radius = outer
	tm.rings = 64
	tm.ring_segments = 20
	mi.mesh = tm
	mi.material_override = mat
	return mi

func _ready() -> void:
	out_dir = ProjectSettings.globalize_path("res://frames_tmp")
	DirAccess.make_dir_recursive_absolute(out_dir)

	# Load system TrueType fonts directly
	font_reg = FontFile.new()
	font_reg.load_dynamic_font("C:/Windows/Fonts/Inter-Regular-slnt=0.ttf")
	font_bold = FontFile.new()
	font_bold.load_dynamic_font("C:/Windows/Fonts/Inter-Bold-slnt=0.ttf")
	font_mono = FontFile.new()
	font_mono.load_dynamic_font("C:/Windows/Fonts/CascadiaMono.ttf")

	# Native 1080x1920 offscreen SubViewport (immune to OS window height clamping!)
	sub_vp = SubViewport.new()
	sub_vp.size = Vector2i(WIDTH, HEIGHT)
	sub_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	sub_vp.msaa_3d = Viewport.MSAA_4X
	sub_vp.transparent_bg = false
	add_child(sub_vp)

	world_root = Node3D.new()
	sub_vp.add_child(world_root)

	# Environment: ACES Filmic + subtle Glow + atmospheric fog
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.031, 0.047, 0.094)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.24, 0.34, 0.54)
	env.ambient_light_energy = 0.85
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.28
	env.glow_bloom = 0.10
	env.glow_hdr_threshold = 1.05
	env.fog_enabled = true
	env.fog_light_color = Color(0.035, 0.055, 0.115)
	env.fog_density = 0.010
	var we := WorldEnvironment.new()
	we.environment = env
	world_root.add_child(we)

	# Camera (tall 9:16 framing — z=19 gives +/-3.68 width, +/-6.54 height!)
	cam = Camera3D.new()
	cam.fov = 38.0
	world_root.add_child(cam)
	cam.look_at_from_position(Vector3(0.0, 0.0, 19.0), Vector3.ZERO, Vector3.UP)

	# Studio 3-point lighting
	key_light = DirectionalLight3D.new()
	key_light.rotation_degrees = Vector3(-38.0, 28.0, 0.0)
	key_light.light_color = Color(0.92, 0.96, 1.0)
	key_light.light_energy = 1.65
	key_light.shadow_enabled = true
	world_root.add_child(key_light)

	rim_light = OmniLight3D.new()
	rim_light.position = Vector3(-4.8, 3.2, 4.0)
	rim_light.light_color = Color(0.22, 0.74, 0.97)
	rim_light.light_energy = 4.2
	rim_light.omni_range = 18.0
	world_root.add_child(rim_light)

	fill_light = OmniLight3D.new()
	fill_light.position = Vector3(5.0, -2.5, 4.2)
	fill_light.light_color = Color(0.65, 0.54, 0.98)
	fill_light.light_energy = 3.6
	fill_light.omni_range = 18.0
	world_root.add_child(fill_light)

	# Ambient floating 3D spheres (deterministic placement)
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261219
	var cols := [
		Color(0.22, 0.74, 0.97),
		Color(0.65, 0.54, 0.98),
		Color(0.20, 0.83, 0.60),
	]
	for i in range(28):
		var c: Color = cols[i % 3]
		var sp := _sphere(rng.randf_range(0.04, 0.10), _mat(c, 0.5, 0.28, c, 0.55))
		var bx := rng.randf_range(-4.2, 4.2)
		var by := rng.randf_range(-6.6, 6.6)
		var bz := rng.randf_range(-6.5, -2.5)
		var spd := rng.randf_range(0.5, 1.3)
		amb_data.append(Vector4(bx, by, bz, spd))
		sp.position = Vector3(bx, by, bz)
		world_root.add_child(sp)
		amb_spheres.append(sp)

	_build_beat1()
	_build_beat2()
	_build_beat3()
	_build_beat4()
	_build_hud()

	_update_scene(0.0)
	_render_all_frames()

func _render_all_frames() -> void:
	# Wait 2 frames for initial Vulkan pipeline compilation & font upload
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	for i in range(TOTAL_FRAMES):
		frame_idx = i
		var t := float(i) / FPS
		_update_scene(t)
		await RenderingServer.frame_post_draw
		var img := sub_vp.get_texture().get_image()
		if img != null and not img.is_empty():
			img.save_png("%s/f-%04d.png" % [out_dir, i])
		if (i + 1) % 60 == 0 or i + 1 == TOTAL_FRAMES:
			print("Rendered %d/%d frames" % [i + 1, TOTAL_FRAMES])
	get_tree().quit(0)

func _build_beat1() -> void:
	b1_group = Node3D.new()
	world_root.add_child(b1_group)
	ring_a = _torus(2.25, 2.38, _mat(Color(0.22, 0.74, 0.97), 0.7, 0.18, Color(0.22, 0.74, 0.97), 1.75))
	ring_b = _torus(2.68, 2.77, _mat(Color(0.65, 0.54, 0.98), 0.7, 0.18, Color(0.65, 0.54, 0.98), 1.55))
	ring_c = _torus(3.05, 3.12, _mat(Color(0.20, 0.83, 0.60), 0.6, 0.22, Color(0.20, 0.83, 0.60), 1.15))
	b1_group.add_child(ring_a)
	b1_group.add_child(ring_b)
	b1_group.add_child(ring_c)
	for i in range(8):
		var sh := _box(Vector3(0.22, 0.22, 0.22), _mat(Color(0.22, 0.74, 0.97), 0.85, 0.12, Color(0.22, 0.74, 0.97), 1.4))
		sh.rotation_degrees = Vector3(45, 45, 0)
		b1_group.add_child(sh)
		shards.append(sh)

func _build_beat2() -> void:
	b2_group = Node3D.new()
	world_root.add_child(b2_group)
	var hull := _mat(Color(0.20, 0.28, 0.44), 0.72, 0.28)
	var cyan := _mat(Color(0.22, 0.74, 0.97), 0.5, 0.2, Color(0.22, 0.74, 0.97), 1.7)
	var violet := _mat(Color(0.65, 0.54, 0.98), 0.5, 0.2, Color(0.65, 0.54, 0.98), 1.6)
	var mint := _mat(Color(0.20, 0.83, 0.60), 0.4, 0.2, Color(0.20, 0.83, 0.60), 1.8)

	# Torso + chest rim + glowing core
	b2_group.add_child(_box(Vector3(1.48, 1.55, 0.88), hull, Vector3(0, -0.05, 0)))
	b2_group.add_child(_box(Vector3(1.56, 0.08, 0.94), cyan, Vector3(0, 0.72, 0)))
	chest_core = _sphere(0.24, cyan, Vector3(0, 0.02, 0.48))
	b2_group.add_child(chest_core)

	# Head + visor + blinking eyes + antenna
	b2_group.add_child(_box(Vector3(1.36, 1.02, 0.82), hull, Vector3(0, 1.40, 0)))
	b2_group.add_child(_box(Vector3(1.06, 0.56, 0.10), _mat(Color(0.03, 0.05, 0.10), 0.9, 0.08), Vector3(0, 1.40, 0.41)))
	eye_l = _sphere(0.115, mint, Vector3(-0.26, 1.42, 0.48))
	eye_r = _sphere(0.115, mint, Vector3(0.26, 1.42, 0.48))
	b2_group.add_child(eye_l)
	b2_group.add_child(eye_r)
	b2_group.add_child(_box(Vector3(0.08, 0.48, 0.08), _mat(Color(0.58, 0.64, 0.72), 0.8, 0.25), Vector3(0, 2.15, 0)))
	b2_group.add_child(_sphere(0.14, violet, Vector3(0, 2.42, 0)))

	# Legs & feet
	for lx in [-0.38, 0.38]:
		b2_group.add_child(_box(Vector3(0.32, 0.86, 0.38), hull, Vector3(lx, -1.24, 0)))
		b2_group.add_child(_box(Vector3(0.46, 0.24, 0.62), cyan, Vector3(lx, -1.72, 0.08)))

	# Left resting arm
	l_shoulder = Node3D.new()
	l_shoulder.position = Vector3(-0.92, 0.46, 0)
	l_shoulder.add_child(_box(Vector3(0.30, 1.05, 0.32), hull, Vector3(0, -0.48, 0)))
	l_shoulder.add_child(_sphere(0.17, cyan, Vector3(0, -1.04, 0)))
	b2_group.add_child(l_shoulder)

	# Right waving arm (shoulder -> elbow -> hand!)
	r_shoulder = Node3D.new()
	r_shoulder.position = Vector3(0.92, 0.46, 0)
	r_shoulder.add_child(_box(Vector3(0.30, 0.84, 0.32), violet, Vector3(0, 0.36, 0)))
	r_elbow = Node3D.new()
	r_elbow.position = Vector3(0, 0.78, 0)
	r_elbow.add_child(_box(Vector3(0.26, 0.78, 0.28), mint, Vector3(0, 0.36, 0)))
	r_elbow.add_child(_sphere(0.20, mint, Vector3(0, 0.82, 0)))
	r_shoulder.add_child(r_elbow)
	b2_group.add_child(r_shoulder)

func _build_beat3() -> void:
	b3_group = Node3D.new()
	world_root.add_child(b3_group)
	var accs := [
		Color(0.22, 0.74, 0.97),
		Color(0.65, 0.54, 0.98),
		Color(0.20, 0.83, 0.60),
	]
	for i in range(3):
		var nx := (i - 1) * 2.05
		var c: Color = accs[i]
		var box := _box(Vector3(1.36, 0.96, 0.42), _mat(Color(0.09, 0.14, 0.26), 0.72, 0.22, c, 0.42), Vector3(nx, 1.15, 0))
		b3_group.add_child(box)
		p_nodes.append(box)
		if i < 2:
			var edge := _box(Vector3(0.69, 0.065, 0.065), _mat(Color(0.22, 0.74, 0.97), 0.3, 0.2, Color(0.22, 0.74, 0.97), 1.45), Vector3(nx + 1.025, 1.15, 0))
			b3_group.add_child(edge)
			p_edges.append(edge)

	p_orb = _sphere(0.11, _mat(Color(0.88, 0.95, 1.0), 0.2, 0.1, Color(0.22, 0.74, 0.97), 2.4), Vector3(-1.025, 1.15, 0.26))
	b3_group.add_child(p_orb)

	# 3 staggered rising 3D bars (aligned cleanly inside right side of metric region!)
	for i in range(3):
		var c: Color = accs[i]
		var bar := _box(Vector3(0.46, 1.0, 0.46), _mat(c, 0.65, 0.22, c, 0.68), Vector3(0.95 + i * 0.67, -2.25, 0))
		b3_group.add_child(bar)
		p_bars.append(bar)

func _build_beat4() -> void:
	b4_group = Node3D.new()
	world_root.add_child(b4_group)
	card_back = _box(Vector3(5.05, 3.60, 0.10), _mat(Color(0.06, 0.10, 0.20), 0.7, 0.3, Color(0.20, 0.83, 0.60), 0.20, 0.55), Vector3(0.32, -0.28, -0.62))
	card_mid = _box(Vector3(5.05, 3.60, 0.12), _mat(Color(0.07, 0.11, 0.22), 0.75, 0.25, Color(0.65, 0.54, 0.98), 0.26, 0.72), Vector3(0.16, -0.14, -0.31))
	card_main = _box(Vector3(5.05, 3.60, 0.16), _mat(Color(0.045, 0.075, 0.15), 0.80, 0.22), Vector3.ZERO)
	b4_group.add_child(card_back)
	b4_group.add_child(card_mid)
	b4_group.add_child(card_main)

	var cyan_em := _mat(Color(0.22, 0.74, 0.97), 0.4, 0.15, Color(0.22, 0.74, 0.97), 1.45)
	var violet_em := _mat(Color(0.65, 0.54, 0.98), 0.4, 0.15, Color(0.65, 0.54, 0.98), 1.35)
	rim_bars = [
		_box(Vector3(5.12, 0.07, 0.20), cyan_em, Vector3(0, 1.80, 0)),
		_box(Vector3(5.12, 0.07, 0.20), violet_em, Vector3(0, -1.80, 0)),
		_box(Vector3(0.07, 3.67, 0.20), cyan_em, Vector3(-2.53, 0, 0)),
		_box(Vector3(0.07, 3.67, 0.20), violet_em, Vector3(2.53, 0, 0)),
	]
	for rb in rim_bars:
		b4_group.add_child(rb)

func _build_hud() -> void:
	hud_layer = CanvasLayer.new()
	sub_vp.add_child(hud_layer)
	hud_ctrl = Control.new()
	hud_ctrl.size = Vector2(WIDTH, HEIGHT)
	hud_ctrl.draw.connect(_draw_hud)
	hud_layer.add_child(hud_ctrl)

func _draw_centered(f: FontFile, pos: Vector2, txt: String, sz: int, col: Color) -> void:
	var w := f.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x
	hud_ctrl.draw_string(f, Vector2(pos.x - w * 0.5, pos.y), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, col)

func _draw_hud() -> void:
	var t := float(frame_idx) / FPS
	var beat_idx := 1 if t < 2.0 else (2 if t < 4.5 else (3 if t < 7.5 else 4))

	# Persistent Top HUD
	hud_ctrl.draw_circle(Vector2(98, 138), 7.0, Color(0.20, 0.83, 0.60, 1.0))
	hud_ctrl.draw_string(font_mono, Vector2(118, 147), "CANARY v1 · 9:16", HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Color(0.58, 0.64, 0.72, 1.0))
	var chip := StyleBoxFlat.new()
	chip.bg_color = Color(0.06, 0.09, 0.16, 0.82)
	chip.border_color = Color(0.22, 0.74, 0.97, 0.60)
	chip.set_border_width_all(2)
	chip.set_corner_radius_all(24)
	hud_ctrl.draw_style_box(chip, Rect2(728, 114, 262, 48))
	_draw_centered(font_mono, Vector2(859, 146), "BEAT %d/4 · %.2fs" % [beat_idx, t], 22, Color(0.22, 0.74, 0.97, 1.0))

	# Persistent Bottom Progress Bar
	var by := HEIGHT - 220.0
	var bw := WIDTH - 180.0
	var track := StyleBoxFlat.new()
	track.bg_color = Color(0.58, 0.64, 0.72, 0.22)
	track.set_corner_radius_all(4)
	hud_ctrl.draw_style_box(track, Rect2(90, by, bw, 8))
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color(0.22, 0.74, 0.97, 1.0)
	fill.set_corner_radius_all(4)
	hud_ctrl.draw_style_box(fill, Rect2(90, by, maxf(8.0, bw * (float(frame_idx) / float(TOTAL_FRAMES - 1))), 8))
	hud_ctrl.draw_string(font_mono, Vector2(90, by + 42), "godot-movie-maker (4.8)", HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color(0.39, 0.45, 0.55, 1.0))
	var ftxt := "FRAME %03d / %d" % [frame_idx + 1, TOTAL_FRAMES]
	var fw := font_mono.get_string_size(ftxt, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x
	hud_ctrl.draw_string(font_mono, Vector2(990 - fw, by + 42), ftxt, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color(0.39, 0.45, 0.55, 1.0))

	if t < 2.15:
		var op := 1.0 - _rng01(t, 1.80, 2.12)
		_draw_centered(font_mono, Vector2(540, 825), "SPRINT 16 · GODOT 4.8 FORWARD+", 26, Color(0.22, 0.74, 0.97, op))
		_draw_centered(font_bold, Vector2(540, 960), "VIDEO", 136, Color(0.97, 0.98, 0.99, op))
		_draw_centered(font_bold, Vector2(540, 1095), "ENGINE", 136, Color(0.22, 0.74, 0.97, op))
		_draw_centered(font_mono, Vector2(540, 1185), "3D PBR · ACES Glow · MIT", 25, Color(0.89, 0.91, 0.94, op))
	elif t < 4.58:
		var op := _ease_out_cubic(_rng01(t, 2.0, 2.32)) * (1.0 - _rng01(t, 4.24, 4.56))
		_draw_centered(font_mono, Vector2(540, 465), "UNIFIED 3D + 2D RIG", 26, Color(0.65, 0.54, 0.98, op))
		_draw_centered(font_bold, Vector2(540, 540), "Godot 3D Mascot", 66, Color(0.97, 0.98, 0.99, op))
		var pill := StyleBoxFlat.new()
		pill.bg_color = Color(0.06, 0.09, 0.16, 0.85 * op)
		pill.border_color = Color(0.20, 0.83, 0.60, 0.62 * op)
		pill.set_border_width_all(2)
		pill.set_corner_radius_all(22)
		hud_ctrl.draw_style_box(pill, Rect2(148, 1296, 784, 74))
		_draw_centered(font_bold, Vector2(540, 1344), "Forward+ Vulkan · Shadows · Bloom", 30, Color(0.97, 0.98, 0.99, op))
	elif t < 7.58:
		var lt := t - 4.5
		var op := _ease_out_cubic(_rng01(t, 4.5, 4.82)) * (1.0 - _rng01(t, 7.22, 7.55))
		_draw_centered(font_mono, Vector2(540, 495), "3D PIPELINE SCENE", 26, Color(0.20, 0.83, 0.60, op))
		_draw_centered(font_bold, Vector2(540, 570), "Scene → Vulkan → MP4", 62, Color(0.97, 0.98, 0.99, op))
		_draw_centered(font_bold, Vector2(239, 800), "INPUT", 30, Color(0.97, 0.98, 0.99, op))
		_draw_centered(font_bold, Vector2(540, 800), "GODOT", 30, Color(0.97, 0.98, 0.99, op))
		_draw_centered(font_bold, Vector2(841, 800), "MP4", 30, Color(0.97, 0.98, 0.99, op))
		hud_ctrl.draw_string(font_mono, Vector2(126, 1185), "TARGET BENCHMARK", HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Color(0.58, 0.64, 0.72, op))
		var num := int(round(1280.0 * _ease_out_cubic(_rng01(lt, 0.35, 2.15))))
		var ntxt := "%d,%03d" % [num / 1000, num % 1000] if num >= 1000 else str(num)
		hud_ctrl.draw_string(font_bold, Vector2(126, 1280), ntxt, HORIZONTAL_ALIGNMENT_LEFT, -1, 96, Color(0.22, 0.74, 0.97, op))
		hud_ctrl.draw_string(font_reg, Vector2(126, 1335), "frames · Godot 4.8 Movie Maker", HORIZONTAL_ALIGNMENT_LEFT, -1, 27, Color(0.80, 0.84, 0.88, op))
	else:
		var fade := 1.0 - _rng01(t, 9.55, 9.98)
		var op := _ease_out_cubic(_rng01(t, 7.5, 7.85)) * fade
		_draw_centered(font_mono, Vector2(540, 818), "BENCHMARK READY", 26, Color(0.20, 0.83, 0.60, op))
		_draw_centered(font_bold, Vector2(540, 915), "Godot 4.8", 86, Color(0.97, 0.98, 0.99, op))
		_draw_centered(font_reg, Vector2(540, 992), "Forward+ 3D PBR + Unified 2D HUD", 32, Color(0.58, 0.64, 0.72, op))
		_draw_centered(font_mono, Vector2(540, 1072), "MIT · Self-Contained Portable · F:\\", 24, Color(0.22, 0.74, 0.97, op))
		_draw_centered(font_mono, Vector2(540, 1138), "SubViewport 1080×1920 · Fixed 30fps", 22, Color(0.39, 0.45, 0.55, op))

func _update_scene(t: float) -> void:
	for i in range(amb_spheres.size()):
		var d := amb_data[i]
		amb_spheres[i].position = Vector3(
			d.x + sin(t * d.w * 0.5 + float(i)) * 0.35,
			d.y + cos(t * d.w * 0.4 + float(i)) * 0.45,
			d.z
		)

	b1_group.visible = t < 2.15
	b2_group.visible = t >= 2.0 and t < 4.58
	b3_group.visible = t >= 4.5 and t < 7.58
	b4_group.visible = t >= 7.5

	if b1_group.visible:
		var pop := _ease_out_back(_rng01(t, 0.0, 0.58))
		b1_group.scale = Vector3.ONE * maxf(0.01, pop * 1.15)
		ring_a.rotation_degrees = Vector3(68.0 + sin(t * 1.1) * 14.0, t * 42.0, t * 18.0)
		ring_b.rotation_degrees = Vector3(-52.0 + cos(t * 0.9) * 14.0, -t * 36.0, 35.0)
		ring_c.rotation_degrees = Vector3(24.0, t * 28.0, -t * 22.0)
		for i in range(shards.size()):
			var a := float(i) * (TAU / 8.0) + t * 0.85
			shards[i].position = Vector3(cos(a) * 3.05, sin(a) * 2.55, sin(a * 2.0) * 0.85)
			shards[i].rotation_degrees = Vector3(t * 90.0, t * 120.0 + float(i) * 30.0, 0)
		cam.position = Vector3(sin(t * 0.5) * 0.45, 0.15, 19.0)
		cam.look_at(Vector3.ZERO, Vector3.UP)

	elif b2_group.visible:
		var lt := t - 2.0
		var enter_x := -2.2 * (1.0 - _ease_out_back(_rng01(lt, 0.0, 0.52)))
		b2_group.position = Vector3(enter_x, sin(lt * 3.2) * 0.09 + 0.15, 0)
		b2_group.rotation_degrees = Vector3(0, sin(lt * 0.9) * 14.0 - 6.0, 0)
		# In Godot Y-up, negative Z rotation swings (0, +Y) OUTWARD-RIGHT (+X, +Y)!
		r_shoulder.rotation_degrees = Vector3(0, 0, -58.0 + sin(lt * 8.2) * 18.0)
		r_elbow.rotation_degrees = Vector3(0, 0, 18.0 + sin(lt * 8.2 - 0.55) * 26.0)
		l_shoulder.rotation_degrees = Vector3(0, 0, 12.0 + sin(lt * 3.2) * 5.0)
		var blink := 0.14 if ((lt > 0.72 and lt < 0.86) or (lt > 1.82 and lt < 1.96)) else 1.0
		eye_l.scale = Vector3(1, blink, 1)
		eye_r.scale = Vector3(1, blink, 1)
		chest_core.scale = Vector3.ONE * (1.0 + 0.16 * sin(lt * 6.0))
		cam.position = Vector3(0.35, 0.25, 16.5)
		cam.look_at(Vector3(0, 0.15, 0), Vector3.UP)

	elif b3_group.visible:
		var lt := t - 4.5
		for i in range(3):
			var nk := maxf(0.01, _ease_out_back(_rng01(lt, 0.06 + i * 0.14, 0.54 + i * 0.14)))
			p_nodes[i].scale = Vector3.ONE * nk
		for i in range(2):
			var ck := maxf(0.01, _ease_in_out_cubic(_rng01(lt, 0.25 + i * 0.26, 0.88 + i * 0.26)))
			p_edges[i].scale = Vector3(ck, 1, 1)
		var flow := fmod(lt * 1.1, 2.0)
		var ox := lerpf(-1.35, -0.70, flow) if flow < 1.0 else lerpf(0.70, 1.35, flow - 1.0)
		p_orb.position = Vector3(ox, 1.15, 0.28)
		var heights := [0.95, 1.35, 1.78]
		for i in range(3):
			var bk := maxf(0.05, _ease_out_back(_rng01(lt, 0.62 + i * 0.14, 1.28 + i * 0.14)))
			var bh: float = heights[i] * bk
			p_bars[i].scale = Vector3(1, bh, 1)
			p_bars[i].position.y = -2.25 + bh * 0.5
		cam.position = Vector3(0.0, 0.0, 19.0)
		cam.look_at(Vector3.ZERO, Vector3.UP)

	else:
		var lt := t - 7.5
		var lift := (1.0 - _ease_out_cubic(_rng01(lt, 0.0, 0.68))) * -1.4
		b4_group.position = Vector3(0, lift, 0)
		b4_group.rotation_degrees = Vector3(sin(lt * 0.8) * 5.0, sin(lt * 0.65) * 11.0, 0)
		cam.position = Vector3(0, 0.0, 19.2)
		cam.look_at(Vector3.ZERO, Vector3.UP)

	hud_ctrl.queue_redraw()
