class_name WitchPlayer
extends CharacterBody2D
## Spellblade Witch — 3/4 Top-Down 8-Directional Movement + Sheathed Idle/Walk!
## Idle & Walk: NO weapon visible (uses Front / Back / Side sprites!)
## Attack / Parry / Infuse: DRAWS glowing Arcane Sword (side attack sheet OR directional SlashArc!)

enum State {
	IDLE,
	RUN,
	DASH,
	COMBO_1,
	COMBO_2,
	COMBO_3,
	PARRY_STANCE,
	PARRY_COUNTER,
	INFUSING,
	SKILL_Q,
	SKILL_W,
	SKILL_E,
	SKILL_R,
	SKILL_ULT,
	HURT,
	DEFEATED,
}

enum FacingView { FRONT, BACK, LEFT, RIGHT }

const STATE_NAMES := {
	State.IDLE: "IDLE",
	State.RUN: "RUN",
	State.DASH: "DASH",
	State.COMBO_1: "COMBO_1",
	State.COMBO_2: "COMBO_2",
	State.COMBO_3: "COMBO_3",
	State.PARRY_STANCE: "PARRY_STANCE",
	State.PARRY_COUNTER: "PARRY_COUNTER",
	State.INFUSING: "INFUSING",
	State.SKILL_Q: "TINH KIẾM (Q)",
	State.SKILL_W: "NGUYỆT LUÂN (E)",
	State.SKILL_E: "TINH BỘ (SPACE)",
	State.SKILL_R: "MƯA SAO (R)",
	State.SKILL_ULT: "THIÊN HÀ DIỆT THẾ (T)",
	State.HURT: "BỊ ĐÁNH",
	State.DEFEATED: "NGÃ GỤC",
}

const VIEW_NAMES := {
	FacingView.FRONT: "TRỰC DIỆN",
	FacingView.BACK: "SAU LƯNG",
	FacingView.LEFT: "TRÁI",
	FacingView.RIGHT: "PHẢI",
}

const BASE_ATK := 20.0
const SKILL_CD_Q := 1.2
const SKILL_CD_W := 3.0
const SKILL_CD_E := 2.5
const SKILL_CD_R := 6.0
const SKILL_CD_ULT := 14.0
const SKILL_MANA_ULT := 35.0
const WALK_SPEED := 136.0
const DASH_SPEED := 305.0
const INPUT_BUFFER_TIME := 0.12
const PERFECT_PARRY_WINDOW := 0.18
const BOUNDS_MIN := Vector2(36.0, 134.0)
const BOUNDS_MAX := Vector2(604.0, 330.0)

var state: int = State.IDLE
var facing: float = 1.0
var facing_view: int = FacingView.FRONT  # Start facing the player directly (trực diện)!
var aim_dir: Vector2 = Vector2.DOWN

var _state_timer: float = 0.0
var _attack_buffer: float = 0.0
var _parry_buffer: float = 0.0
var _queued_skill: String = ""
var _queued_skill_timer: float = 0.0
var _combo_queued: bool = false
var _lunge_applied: bool = false
var _attack_hit_ids: Dictionary = {}
var _wave_spawned: bool = false
var _slash_spawned: bool = false
var _walk_timer: float = 0.0
var _parry_elapsed: float = 0.0
var _invuln_timer: float = 0.0
var _infuse_target_element: int = GameState.Element.FIRE
var _infuse_applied: bool = false
var _parry_ring_alpha: float = 0.0
var _weapon_drawn: bool = false
var _lift_y: float = 0.0
var _mouse_active: bool = false

var infusion: SwordInfusionComponent
var _shadow: Polygon2D
var _aim_arc_node: Node2D
var _front_sprite: Sprite2D
var _front_em: Sprite2D
var _front_em_mat: ShaderMaterial
var _back_sprite: Sprite2D
var _back_em: Sprite2D
var _walk_right_sprite: Sprite2D
var _walk_right_em: Sprite2D
var _walk_left_sprite: Sprite2D
var _walk_left_em: Sprite2D
var _walk_em_mat: ShaderMaterial
var _atk_sprite: Sprite2D
var _atk_em: Sprite2D
var _atk_em_mat: ShaderMaterial
var _front_atk_sprite: Sprite2D
var _front_atk_em: Sprite2D
var _back_atk_sprite: Sprite2D
var _back_atk_em: Sprite2D
var _skill_q_sprite: Sprite2D
var _skill_q_em: Sprite2D
var _skill_w_sprite: Sprite2D
var _skill_w_em: Sprite2D
var _skill_blink_sprite: Sprite2D
var _skill_blink_em: Sprite2D
var _skill_r_sprite: Sprite2D
var _skill_r_em: Sprite2D
var _hurt_sprite: Sprite2D
var _hurt_em: Sprite2D
var _hurt_flash_mat: ShaderMaterial
var _hurt_flash_timer: float = 0.0
var _defeated_sprite: Sprite2D
var _defeated_em: Sprite2D
var _skill_em_mat: ShaderMaterial
var _moon_ring_node: Node2D
var _moon_ring_prog: float = 1.0
var _skill_action_done: bool = false
var _cd_q: float = 0.0
var _cd_w: float = 0.0
var _cd_e: float = 0.0
var _cd_r: float = 0.0
var _cd_ult: float = 0.0
var _sword_light: PointLight2D
var _blade_particles: GPUParticles2D
var _parry_fx: Node2D
var _hand_sword_pivot: Node2D
var _hand_sword: Sprite2D
var _hand_sword_em: Sprite2D
var _hand_sword_pivot_2: Node2D
var _hand_sword_2: Sprite2D
var _hand_sword_em_2: Sprite2D
var _hand_sword_em_mat: ShaderMaterial
var _hair_sprite: Sprite2D
var _hair_em: Sprite2D
var _yawn_sprite: Sprite2D
var _yawn_em: Sprite2D
var _idle_phase: int = 0       # 0 = rest, 1 = hair_brush, 2 = yawn
var _idle_timer: float = 0.0
var _idle_next_hair: bool = true
var _idle_anim_elapsed: float = 0.0
var _hitbox: Area2D
var _hitbox_shape: CollisionShape2D


func _ready() -> void:
	add_to_group("player")
	collision_layer = 2  # Player
	collision_mask = 0   # Free 2.5D movement inside meadow bounds

	var col := CollisionShape2D.new()
	var circ := CircleShape2D.new()
	circ.radius = 12.0
	col.shape = circ
	col.position = Vector2(0, -10)
	add_child(col)

	infusion = SwordInfusionComponent.new()
	add_child(infusion)

	_build_visuals()
	_build_hitbox()

	EventBus.blade_infused.connect(_on_blade_infused)
	EventBus.blade_infusion_ended.connect(_on_blade_infusion_ended)
	_emit_hud_state()


func _build_visuals() -> void:
	# Soft elliptical ground contact shadow (scales dynamically during levitation & blink!)
	_shadow = Polygon2D.new()
	var spts := PackedVector2Array()
	for i in range(16):
		var a := TAU * i / 16.0
		spts.append(Vector2(cos(a) * 18.0, sin(a) * 5.0))
	_shadow.polygon = spts
	_shadow.color = Color(0.04, 0.04, 0.09, 0.45)
	_shadow.position = Vector2(0, -1)
	add_child(_shadow)

	# Subtle ground starlight aim arc pointing toward the mouse cursor
	_aim_arc_node = Node2D.new()
	_aim_arc_node.position = Vector2(0, -2)
	_aim_arc_node.z_index = -2
	var am_mat := CanvasItemMaterial.new()
	am_mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	am_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_aim_arc_node.material = am_mat
	_aim_arc_node.draw.connect(_draw_ground_aim_arc)
	add_child(_aim_arc_node)

	# 1. Front View (Idle / Walk South — NO WEAPON!)
	_front_sprite = Sprite2D.new()
	_front_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_front_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_front_normal.png"
	)
	_front_sprite.hframes = 8
	_front_sprite.centered = false
	_front_sprite.offset = Vector2(-48, -92)
	add_child(_front_sprite)

	_front_em_mat = SpriteHelper.make_emission_material(0.55, Color("#4CE0E8"), 0.0, 2.2, 0.14)
	_front_em = Sprite2D.new()
	_front_em.texture = load("res://assets/sprites/witch_spellblade/witch_front_emission.png")
	_front_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_front_em.hframes = 8
	_front_em.centered = false
	_front_em.offset = Vector2(-48, -92)
	_front_em.material = _front_em_mat
	add_child(_front_em)

	# 1b. Idle Hair-Brushing Animation (7 frames, NO WEAPON)
	_hair_sprite = Sprite2D.new()
	_hair_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_idle_hair_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_idle_hair_normal.png"
	)
	_hair_sprite.hframes = 7
	_hair_sprite.centered = false
	_hair_sprite.offset = Vector2(-48, -92)
	add_child(_hair_sprite)

	_hair_em = Sprite2D.new()
	_hair_em.texture = load("res://assets/sprites/witch_spellblade/witch_idle_hair_emission.png")
	_hair_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_hair_em.hframes = 7
	_hair_em.centered = false
	_hair_em.offset = Vector2(-48, -92)
	_hair_em.material = _front_em_mat
	add_child(_hair_em)

	# 1c. Idle Sleepy Yawn Animation (8 frames, NO WEAPON)
	_yawn_sprite = Sprite2D.new()
	_yawn_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_idle_yawn_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_idle_yawn_normal.png"
	)
	_yawn_sprite.hframes = 8
	_yawn_sprite.centered = false
	_yawn_sprite.offset = Vector2(-48, -92)
	add_child(_yawn_sprite)

	_yawn_em = Sprite2D.new()
	_yawn_em.texture = load("res://assets/sprites/witch_spellblade/witch_idle_yawn_emission.png")
	_yawn_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_yawn_em.hframes = 8
	_yawn_em.centered = false
	_yawn_em.offset = Vector2(-48, -92)
	_yawn_em.material = _front_em_mat
	add_child(_yawn_em)

	# 2. Back View (Walk / Idle North — NO WEAPON!)
	_back_sprite = Sprite2D.new()
	_back_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_back_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_back_normal.png"
	)
	_back_sprite.hframes = 8
	_back_sprite.centered = false
	_back_sprite.offset = Vector2(-48, -92)
	add_child(_back_sprite)

	_back_em = Sprite2D.new()
	_back_em.texture = load("res://assets/sprites/witch_spellblade/witch_back_emission.png")
	_back_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_back_em.hframes = 8
	_back_em.centered = false
	_back_em.offset = Vector2(-48, -92)
	_back_em.material = SpriteHelper.make_emission_material(0.55, Color("#8CE8FF"), 0.0, 2.0, 0.12)
	add_child(_back_em)

	# 3. True 8-frame Side Walk Views (distinct Right & Left sprites — NO WEAPON!)
	_walk_em_mat = SpriteHelper.make_emission_material(0.55, Color("#4CE0E8"), 0.0, 2.5, 0.12)

	_walk_right_sprite = Sprite2D.new()
	_walk_right_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_walk_right_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_walk_right_normal.png"
	)
	_walk_right_sprite.hframes = 8
	_walk_right_sprite.centered = false
	_walk_right_sprite.offset = Vector2(-48, -92)
	add_child(_walk_right_sprite)

	_walk_right_em = Sprite2D.new()
	_walk_right_em.texture = load("res://assets/sprites/witch_spellblade/witch_walk_right_emission.png")
	_walk_right_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_walk_right_em.hframes = 8
	_walk_right_em.centered = false
	_walk_right_em.offset = Vector2(-48, -92)
	_walk_right_em.material = _walk_em_mat
	add_child(_walk_right_em)

	_walk_left_sprite = Sprite2D.new()
	_walk_left_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_walk_left_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_walk_left_normal.png"
	)
	_walk_left_sprite.hframes = 8
	_walk_left_sprite.centered = false
	_walk_left_sprite.offset = Vector2(-44, -92)
	add_child(_walk_left_sprite)

	_walk_left_em = Sprite2D.new()
	_walk_left_em.texture = load("res://assets/sprites/witch_spellblade/witch_walk_left_emission.png")
	_walk_left_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_walk_left_em.hframes = 8
	_walk_left_em.centered = false
	_walk_left_em.offset = Vector2(-44, -92)
	_walk_left_em.material = _walk_em_mat
	add_child(_walk_left_em)

	# 4. Side Attack Sprite (8 frames, 128x96 — natively faces LEFT, flip_h for RIGHT!)
	_atk_sprite = Sprite2D.new()
	_atk_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_attack_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_attack_normal.png"
	)
	_atk_sprite.hframes = 8
	_atk_sprite.centered = false
	_atk_sprite.offset = Vector2(-64, -92)
	add_child(_atk_sprite)

	_atk_em_mat = SpriteHelper.make_emission_material(1.55, Color("#8CE8FF"), 0.0, 3.5, 0.14)
	_atk_em = Sprite2D.new()
	_atk_em.texture = load("res://assets/sprites/witch_spellblade/witch_attack_emission.png")
	_atk_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_atk_em.hframes = 8
	_atk_em.centered = false
	_atk_em.offset = Vector2(-64, -92)
	_atk_em.material = _atk_em_mat
	add_child(_atk_em)

	# 4b. Front Twin Floating Runic Swords Attack (8 frames, 128x96, anchor x=64, foot y=92)
	_front_atk_sprite = Sprite2D.new()
	_front_atk_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_front_attack_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_front_attack_normal.png"
	)
	_front_atk_sprite.hframes = 8
	_front_atk_sprite.centered = false
	_front_atk_sprite.offset = Vector2(-64, -92)
	add_child(_front_atk_sprite)

	_front_atk_em = Sprite2D.new()
	_front_atk_em.texture = load("res://assets/sprites/witch_spellblade/witch_front_attack_emission.png")
	_front_atk_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_front_atk_em.hframes = 8
	_front_atk_em.centered = false
	_front_atk_em.offset = Vector2(-64, -92)
	_front_atk_em.material = _atk_em_mat
	add_child(_front_atk_em)

	# 4c. Back Starlight Slash Attack (8 frames, 128x96, anchor x=64, foot y=92)
	_back_atk_sprite = Sprite2D.new()
	_back_atk_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_back_attack_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_back_attack_normal.png"
	)
	_back_atk_sprite.hframes = 8
	_back_atk_sprite.centered = false
	_back_atk_sprite.offset = Vector2(-64, -92)
	add_child(_back_atk_sprite)

	_back_atk_em = Sprite2D.new()
	_back_atk_em.texture = load("res://assets/sprites/witch_spellblade/witch_back_attack_emission.png")
	_back_atk_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_back_atk_em.hframes = 8
	_back_atk_em.centered = false
	_back_atk_em.offset = Vector2(-64, -92)
	_back_atk_em.material = _atk_em_mat
	add_child(_back_atk_em)

	# 4d. Astral Skill Sprite Sheets (8 frames each, 144x128, locked 74px body height, foot_y=112, natively face RIGHT!)
	_skill_em_mat = SpriteHelper.make_emission_material(1.85, Color("#88B4FF"), 0.0, 4.0, 0.14)

	_skill_q_sprite = Sprite2D.new()
	_skill_q_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_skill_q_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_skill_q_normal.png"
	)
	_skill_q_sprite.hframes = 8
	_skill_q_sprite.centered = false
	_skill_q_sprite.offset = Vector2(-72, -112)
	add_child(_skill_q_sprite)

	_skill_q_em = Sprite2D.new()
	_skill_q_em.texture = load("res://assets/sprites/witch_spellblade/witch_skill_q_emission.png")
	_skill_q_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_skill_q_em.hframes = 8
	_skill_q_em.centered = false
	_skill_q_em.offset = Vector2(-72, -112)
	_skill_q_em.material = _skill_em_mat
	add_child(_skill_q_em)

	_skill_w_sprite = Sprite2D.new()
	_skill_w_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_skill_w_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_skill_w_normal.png"
	)
	_skill_w_sprite.hframes = 8
	_skill_w_sprite.centered = false
	_skill_w_sprite.offset = Vector2(-72, -112)
	add_child(_skill_w_sprite)

	_skill_w_em = Sprite2D.new()
	_skill_w_em.texture = load("res://assets/sprites/witch_spellblade/witch_skill_w_emission.png")
	_skill_w_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_skill_w_em.hframes = 8
	_skill_w_em.centered = false
	_skill_w_em.offset = Vector2(-72, -112)
	_skill_w_em.material = _skill_em_mat
	add_child(_skill_w_em)

	_skill_blink_sprite = Sprite2D.new()
	_skill_blink_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_skill_blink_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_skill_blink_normal.png"
	)
	_skill_blink_sprite.hframes = 8
	_skill_blink_sprite.centered = false
	_skill_blink_sprite.offset = Vector2(-72, -112)
	add_child(_skill_blink_sprite)

	_skill_blink_em = Sprite2D.new()
	_skill_blink_em.texture = load("res://assets/sprites/witch_spellblade/witch_skill_blink_emission.png")
	_skill_blink_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_skill_blink_em.hframes = 8
	_skill_blink_em.centered = false
	_skill_blink_em.offset = Vector2(-72, -112)
	_skill_blink_em.material = _skill_em_mat
	add_child(_skill_blink_em)

	_skill_r_sprite = Sprite2D.new()
	_skill_r_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_skill_r_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_skill_r_normal.png"
	)
	_skill_r_sprite.hframes = 8
	_skill_r_sprite.centered = false
	_skill_r_sprite.offset = Vector2(-72, -112)
	add_child(_skill_r_sprite)

	_skill_r_em = Sprite2D.new()
	_skill_r_em.texture = load("res://assets/sprites/witch_spellblade/witch_skill_r_emission.png")
	_skill_r_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_skill_r_em.hframes = 8
	_skill_r_em.centered = false
	_skill_r_em.offset = Vector2(-72, -112)
	_skill_r_em.material = _skill_em_mat
	add_child(_skill_r_em)

	# 4e. Hurt (8 frames, 128x96, foot_y=92) & Defeated / KO (8 frames with floating purple soul!)
	_hurt_flash_mat = SpriteHelper.make_flash_material()
	_hurt_sprite = Sprite2D.new()
	_hurt_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_hurt_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_hurt_normal.png"
	)
	_hurt_sprite.hframes = 8
	_hurt_sprite.centered = false
	_hurt_sprite.offset = Vector2(-64, -92)
	_hurt_sprite.material = _hurt_flash_mat
	add_child(_hurt_sprite)

	_hurt_em = Sprite2D.new()
	_hurt_em.texture = load("res://assets/sprites/witch_spellblade/witch_hurt_emission.png")
	_hurt_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_hurt_em.hframes = 8
	_hurt_em.centered = false
	_hurt_em.offset = Vector2(-64, -92)
	_hurt_em.material = SpriteHelper.make_emission_material(1.75, Color("#C69BFF"), 0.0, 5.0, 0.14)
	add_child(_hurt_em)

	_defeated_sprite = Sprite2D.new()
	_defeated_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/witch_spellblade/witch_defeated_diffuse.png",
		"res://assets/sprites/witch_spellblade/witch_defeated_normal.png"
	)
	_defeated_sprite.hframes = 8
	_defeated_sprite.centered = false
	_defeated_sprite.offset = Vector2(-64, -92)
	add_child(_defeated_sprite)

	_defeated_em = Sprite2D.new()
	_defeated_em.texture = load("res://assets/sprites/witch_spellblade/witch_defeated_emission.png")
	_defeated_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_defeated_em.hframes = 8
	_defeated_em.centered = false
	_defeated_em.offset = Vector2(-64, -92)
	_defeated_em.material = SpriteHelper.make_emission_material(1.95, Color("#B98AFF"), 0.0, 4.0, 0.22)
	add_child(_defeated_em)

	# Expanding Moon Slash ring shockwave overlay (W – Nguyệt Luân)
	_moon_ring_node = Node2D.new()
	_moon_ring_node.position = Vector2(0, -18)
	_moon_ring_node.z_index = 4
	var mrmat := CanvasItemMaterial.new()
	mrmat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	mrmat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_moon_ring_node.material = mrmat
	_moon_ring_node.draw.connect(_draw_moon_slash_ring)
	add_child(_moon_ring_node)

	# 5. Dynamic PointLight2D (soft starlight when sheathed, BRIGHT flare when sword drawn!)
	_sword_light = PointLight2D.new()
	_sword_light.texture = load("res://assets/sprites/environment/light_radial.png")
	_sword_light.color = Color("#A8E8FF")
	_sword_light.energy = 0.85
	_sword_light.texture_scale = 1.25
	_sword_light.position = Vector2(0, -32)
	add_child(_sword_light)

	# 6. Elemental Blade Particles (active when infused & drawn)
	_blade_particles = GPUParticles2D.new()
	_blade_particles.amount = 18
	_blade_particles.lifetime = 0.55
	_blade_particles.emitting = false
	_blade_particles.position = Vector2(0, -32)
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(12, 10, 0)
	pm.direction = Vector3(0, -1, 0)
	pm.spread = 45.0
	pm.initial_velocity_min = 12.0
	pm.initial_velocity_max = 36.0
	pm.gravity = Vector3(0, -28, 0)
	pm.scale_min = 1.5
	pm.scale_max = 2.8
	_blade_particles.process_material = pm
	var pmat := CanvasItemMaterial.new()
	pmat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	pmat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_blade_particles.material = pmat
	add_child(_blade_particles)

	# 7. Real Ornate Astral Floating Twin Swords (ONLY shown during BACK view combat/parry/infuse!)
	_hand_sword_pivot = Node2D.new()
	_hand_sword_pivot.position = Vector2(0, -34)
	_hand_sword_pivot.visible = false
	_hand_sword_pivot.z_index = -1
	add_child(_hand_sword_pivot)

	_hand_sword = Sprite2D.new()
	_hand_sword.texture = load("res://assets/sprites/witch_spellblade/magic_sword_diffuse.png")
	_hand_sword.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_hand_sword.centered = false
	_hand_sword.offset = Vector2(-8, -10)
	_hand_sword_pivot.add_child(_hand_sword)

	_hand_sword_em_mat = SpriteHelper.make_emission_material(1.9, Color("#9D8CFF"), 0.0, 4.0, 0.14)
	_hand_sword_em = Sprite2D.new()
	_hand_sword_em.texture = load("res://assets/sprites/witch_spellblade/magic_sword_emission.png")
	_hand_sword_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_hand_sword_em.centered = false
	_hand_sword_em.offset = Vector2(-8, -10)
	_hand_sword_em.material = _hand_sword_em_mat
	_hand_sword_pivot.add_child(_hand_sword_em)

	_hand_sword_pivot_2 = Node2D.new()
	_hand_sword_pivot_2.position = Vector2(0, -34)
	_hand_sword_pivot_2.visible = false
	_hand_sword_pivot_2.z_index = -1
	add_child(_hand_sword_pivot_2)

	_hand_sword_2 = Sprite2D.new()
	_hand_sword_2.texture = load("res://assets/sprites/witch_spellblade/magic_sword_diffuse.png")
	_hand_sword_2.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_hand_sword_2.centered = false
	_hand_sword_2.offset = Vector2(-8, -10)
	_hand_sword_pivot_2.add_child(_hand_sword_2)

	_hand_sword_em_2 = Sprite2D.new()
	_hand_sword_em_2.texture = load("res://assets/sprites/witch_spellblade/magic_sword_emission.png")
	_hand_sword_em_2.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_hand_sword_em_2.centered = false
	_hand_sword_em_2.offset = Vector2(-8, -10)
	_hand_sword_em_2.material = _hand_sword_em_mat
	_hand_sword_pivot_2.add_child(_hand_sword_em_2)

	# 8. Directional Parry Rune Shield Overlay
	_parry_fx = Node2D.new()
	_parry_fx.draw.connect(_draw_parry_shield)
	_parry_fx.position = Vector2(0, -30)
	add_child(_parry_fx)

	_apply_sprite_mode(false, 0)


func _build_hitbox() -> void:
	_hitbox = Area2D.new()
	_hitbox.collision_layer = 0
	_hitbox.collision_mask = 4  # Enemies
	_hitbox.monitoring = false
	_hitbox_shape = CollisionShape2D.new()
	var circ := CircleShape2D.new()
	circ.radius = 36.0
	_hitbox_shape.shape = circ
	_hitbox_shape.position = Vector2(0, -12)
	_hitbox.add_child(_hitbox_shape)
	add_child(_hitbox)


func _hide_all_sprites() -> void:
	_front_sprite.visible = false
	_front_em.visible = false
	_hair_sprite.visible = false
	_hair_em.visible = false
	_yawn_sprite.visible = false
	_yawn_em.visible = false
	_back_sprite.visible = false
	_back_em.visible = false
	_walk_right_sprite.visible = false
	_walk_right_em.visible = false
	_walk_left_sprite.visible = false
	_walk_left_em.visible = false
	_atk_sprite.visible = false
	_atk_em.visible = false
	_front_atk_sprite.visible = false
	_front_atk_em.visible = false
	_back_atk_sprite.visible = false
	_back_atk_em.visible = false
	_skill_q_sprite.visible = false
	_skill_q_em.visible = false
	_skill_w_sprite.visible = false
	_skill_w_em.visible = false
	_skill_blink_sprite.visible = false
	_skill_blink_em.visible = false
	_skill_r_sprite.visible = false
	_skill_r_em.visible = false
	_hurt_sprite.visible = false
	_hurt_em.visible = false
	_defeated_sprite.visible = false
	_defeated_em.visible = false


func _apply_sprite_mode(draw_weapon: bool, frame_idx: int, bob_y: float = 0.0) -> void:
	_weapon_drawn = draw_weapon
	_hide_all_sprites()
	# All 4 directions now have dedicated 8-frame hand-drawn attack sheets — no detached floating pivots needed!
	_hand_sword_pivot.visible = false
	_hand_sword_pivot_2.visible = false

	if draw_weapon:
		var f8 := clampi(frame_idx, 0, 7)
		match facing_view:
			FacingView.LEFT, FacingView.RIGHT:
				_atk_sprite.visible = true
				_atk_em.visible = true
				_atk_sprite.frame = f8
				_atk_em.frame = f8
				# Side attack sheet natively faces LEFT; flip horizontally when attacking RIGHT!
				var flip_r := facing > 0
				_atk_sprite.flip_h = flip_r
				_atk_em.flip_h = flip_r
				_atk_sprite.position.y = bob_y
				_atk_em.position.y = bob_y
			FacingView.FRONT:
				_front_atk_sprite.visible = true
				_front_atk_em.visible = true
				_front_atk_sprite.frame = f8
				_front_atk_em.frame = f8
				_front_atk_sprite.position.y = bob_y
				_front_atk_em.position.y = bob_y
			FacingView.BACK:
				_back_atk_sprite.visible = true
				_back_atk_em.visible = true
				_back_atk_sprite.frame = f8
				_back_atk_em.frame = f8
				var flip_br := aim_dir.x > 0.1
				_back_atk_sprite.flip_h = flip_br
				_back_atk_em.flip_h = flip_br
				_back_atk_sprite.position.y = bob_y
				_back_atk_em.position.y = bob_y
	else:
		var f8 := clampi(frame_idx, 0, 7)
		match facing_view:
			FacingView.FRONT:
				_front_sprite.visible = true
				_front_em.visible = true
				_front_sprite.frame = f8
				_front_em.frame = f8
				_front_sprite.position.y = bob_y
				_front_em.position.y = bob_y
			FacingView.BACK:
				_back_sprite.visible = true
				_back_em.visible = true
				_back_sprite.frame = f8
				_back_em.frame = f8
				_back_sprite.position.y = bob_y
				_back_em.position.y = bob_y
			FacingView.RIGHT:
				_walk_right_sprite.visible = true
				_walk_right_em.visible = true
				_walk_right_sprite.frame = f8
				_walk_right_em.frame = f8
				_walk_right_sprite.position.y = bob_y
				_walk_right_em.position.y = bob_y
			FacingView.LEFT:
				_walk_left_sprite.visible = true
				_walk_left_em.visible = true
				_walk_left_sprite.frame = f8
				_walk_left_em.frame = f8
				_walk_left_sprite.position.y = bob_y
				_walk_left_em.position.y = bob_y


func _update_facing_from_vec(dir: Vector2) -> void:
	if dir.length_squared() < 0.01:
		return
	aim_dir = dir.normalized()
	# Always sync horizontal flip (left/right) even on steep vertical diagonals so skills & projectiles match!
	if absf(aim_dir.x) > 0.08:
		facing = 1.0 if aim_dir.x > 0.0 else -1.0
	# Slight horizontal preference (1.10) avoids awkward flicker at 45-degree diagonals
	if absf(aim_dir.x) * 1.10 >= absf(aim_dir.y):
		facing_view = FacingView.RIGHT if aim_dir.x >= 0.0 else FacingView.LEFT
	else:
		facing_view = FacingView.FRONT if aim_dir.y > 0.0 else FacingView.BACK
	_sync_directional_nodes()


func _sync_directional_nodes() -> void:
	if _sword_light != null:
		_sword_light.position = aim_dir * (24.0 if _weapon_drawn else 8.0) + Vector2(0.0, -28.0 + _lift_y)
	if _blade_particles != null and _sword_light != null:
		_blade_particles.position = _sword_light.position
	if _parry_fx != null:
		_parry_fx.position = Vector2(0.0, -26.0 + _lift_y) + aim_dir * 18.0
	if _hitbox_shape != null:
		_hitbox_shape.position = Vector2(0.0, -14.0) + aim_dir * 30.0


func _emit_hud_state() -> void:
	var weapon_txt := "RÚT KIẾM" if _weapon_drawn else "CẤT KIẾM"
	EventBus.combat_state_changed.emit("%s | %s (%s)" % [STATE_NAMES[state], VIEW_NAMES[facing_view], weapon_txt])


func _set_state(new_state: int) -> void:
	state = new_state
	_state_timer = 0.0
	_combo_queued = false
	_lunge_applied = false
	_attack_hit_ids.clear()
	_wave_spawned = false
	_slash_spawned = false
	_skill_action_done = false
	_hitbox.monitoring = false
	_lift_y = 0.0
	_weapon_drawn = new_state in [
		State.COMBO_1, State.COMBO_2, State.COMBO_3,
		State.PARRY_STANCE, State.PARRY_COUNTER, State.INFUSING,
		State.SKILL_Q, State.SKILL_W, State.SKILL_E, State.SKILL_R, State.SKILL_ULT
	]
	# Preserve facing direction naturally when entering IDLE (no jarring snap to FRONT!)
	if new_state == State.IDLE:
		_idle_phase = 0
		_idle_timer = 0.0
		_idle_anim_elapsed = 0.0
		_hand_sword_pivot.visible = false
		_hand_sword_pivot_2.visible = false
	elif new_state == State.RUN:
		_walk_timer = 0.0
	_sync_directional_nodes()
	_emit_hud_state()


func _finish_action(move_vec: Vector2) -> void:
	# Consume buffered actions first for snappy combat chaining!
	if _queued_skill_timer > 0.0 and _queued_skill != "":
		var sk := _queued_skill
		_queued_skill = ""
		_queued_skill_timer = 0.0
		if sk == "q" and _try_cast_skill_q(move_vec):
			return
		if sk == "w" and _try_cast_skill_w():
			return
		if sk == "r" and _try_cast_skill_r(move_vec):
			return
		if sk == "ult" and _try_cast_skill_ult():
			return
	if _parry_buffer > 0.0:
		_parry_buffer = 0.0
		_start_parry(move_vec)
		return
	if _attack_buffer > 0.0:
		_start_combo_1(move_vec)
		return
	# Seamless direct transition into RUN when WASD is held (eliminates 1-frame IDLE stutter!)
	if move_vec.length() > 0.1:
		_update_facing_from_vec(move_vec)
		_set_state(State.RUN)
		_apply_sprite_mode(false, 1, 0.0)
	else:
		_set_state(State.IDLE)


func _physics_process(delta: float) -> void:
	if _invuln_timer > 0.0:
		_invuln_timer -= delta
	if _hurt_flash_timer > 0.0:
		_hurt_flash_timer = maxf(_hurt_flash_timer - delta, 0.0)
		_hurt_flash_mat.set_shader_parameter("flash_color", Color(1.0, 0.45, 0.45, 1.0))
		_hurt_flash_mat.set_shader_parameter("flash_amount", clampf(_hurt_flash_timer / 0.16, 0.0, 1.0))
	else:
		_hurt_flash_mat.set_shader_parameter("flash_amount", 0.0)
	if _attack_buffer > 0.0:
		_attack_buffer -= delta
	if _parry_buffer > 0.0:
		_parry_buffer -= delta
	if _queued_skill_timer > 0.0:
		_queued_skill_timer -= delta
		if _queued_skill_timer <= 0.0:
			_queued_skill = ""
	if _parry_ring_alpha > 0.0:
		_parry_ring_alpha = maxf(_parry_ring_alpha - delta * 3.5, 0.0)
		_parry_fx.queue_redraw()
	if _moon_ring_prog < 1.0:
		_moon_ring_prog = minf(_moon_ring_prog + delta * 2.8, 1.0)
		_moon_ring_node.queue_redraw()

	_tick_skill_cooldowns(delta)

	if state in [State.IDLE, State.RUN]:
		GameState.add_stamina(22.0 * delta)
	if state != State.DEFEATED:
		GameState.add_cat_mana(2.2 * delta)

	var move_vec := Input.get_vector("move_left", "move_right", "move_up", "move_down")

	# Block combat input while recoiling from hit or knocked out
	if state not in [State.HURT, State.DEFEATED]:
		# Buffer combat inputs cleanly across state boundaries
		if Input.is_action_just_pressed("attack"):
			_attack_buffer = INPUT_BUFFER_TIME
			if state in [State.COMBO_1, State.COMBO_2]:
				_combo_queued = true
		if Input.is_action_just_pressed("parry"):
			_parry_buffer = INPUT_BUFFER_TIME
		if Input.is_action_just_pressed("skill_q"):
			_queued_skill = "q"
			_queued_skill_timer = 0.14
		elif Input.is_action_just_pressed("skill_w"):
			_queued_skill = "w"
			_queued_skill_timer = 0.14
		elif Input.is_action_just_pressed("skill_r"):
			_queued_skill = "r"
			_queued_skill_timer = 0.14
		elif Input.is_action_just_pressed("skill_ult"):
			_queued_skill = "ult"
			_queued_skill_timer = 0.14

		# Space/Shift – Tinh Bộ (Star Blink) can cancel normal attacks & movement immediately (NO early return!)
		if (Input.is_action_just_pressed("skill_e") or Input.is_action_just_pressed("dash")) and state in [State.IDLE, State.RUN, State.COMBO_1, State.COMBO_2, State.COMBO_3]:
			_try_cast_skill_e(move_vec)

		if state in [State.IDLE, State.RUN]:
			if _queued_skill_timer > 0.0 and _queued_skill != "":
				var sk := _queued_skill
				var cast_ok := false
				if sk == "q":
					cast_ok = _try_cast_skill_q(move_vec)
				elif sk == "w":
					cast_ok = _try_cast_skill_w()
				elif sk == "r":
					cast_ok = _try_cast_skill_r(move_vec)
				elif sk == "ult":
					cast_ok = _try_cast_skill_ult()
				if cast_ok:
					_queued_skill = ""
					_queued_skill_timer = 0.0
			elif Input.is_action_just_pressed("infuse_fire"):
				_try_start_infusion(GameState.Element.FIRE)
			elif Input.is_action_just_pressed("infuse_ice"):
				_try_start_infusion(GameState.Element.ICE)
			elif Input.is_action_just_pressed("infuse_lightning"):
				_try_start_infusion(GameState.Element.LIGHTNING)
			elif Input.is_action_just_pressed("cat_detonate"):
				EventBus.cat_detonate_requested.emit(GameState.element_key(infusion.current_element))

	_state_timer += delta

	match state:
		State.IDLE:
			_handle_idle(move_vec, delta)
		State.RUN:
			_handle_run(move_vec, delta)
		State.DASH:
			_handle_dash(move_vec, delta)
		State.COMBO_1:
			_handle_combo(move_vec, delta, 1)
		State.COMBO_2:
			_handle_combo(move_vec, delta, 2)
		State.COMBO_3:
			_handle_combo(move_vec, delta, 3)
		State.PARRY_STANCE:
			_handle_parry(move_vec, delta)
		State.PARRY_COUNTER:
			_handle_parry_counter(move_vec, delta)
		State.INFUSING:
			_handle_infusing(move_vec, delta)
		State.SKILL_Q:
			_handle_skill_q(move_vec, delta)
		State.SKILL_W:
			_handle_skill_w(move_vec, delta)
		State.SKILL_E:
			_handle_skill_e(move_vec, delta)
		State.SKILL_R:
			_handle_skill_r(move_vec, delta)
		State.SKILL_ULT:
			_handle_skill_ult(move_vec, delta)
		State.HURT:
			_handle_hurt(move_vec, delta)
		State.DEFEATED:
			_handle_defeated(delta)

	move_and_slide()
	global_position.x = clampf(global_position.x, BOUNDS_MIN.x, BOUNDS_MAX.x)
	global_position.y = clampf(global_position.y, BOUNDS_MIN.y, BOUNDS_MAX.y)

	# Sync ground shadow dynamically with levitation height (and widen slightly when lying defeated!)
	if state == State.DEFEATED:
		var flat := clampf(_state_timer / 1.1, 0.0, 1.0)
		_shadow.scale = Vector2(lerpf(1.0, 1.48, flat), lerpf(1.0, 1.15, flat))
		_shadow.color.a = 0.42
	else:
		var lift_ratio := clampf(-_lift_y / 28.0, 0.0, 1.0)
		var sh_sc := lerpf(1.0, 0.58, lift_ratio)
		_shadow.scale = Vector2(sh_sc, sh_sc)
		_shadow.color.a = lerpf(0.45, 0.22, lift_ratio)

	# Subtle i-frame flicker after taking damage so invulnerability window is clearly readable
	if _invuln_timer > 0.0 and state in [State.IDLE, State.RUN]:
		modulate.a = 0.62 if (int(Time.get_ticks_msec() / 65) % 2 == 0) else 1.0
	else:
		modulate.a = 1.0

	# Sync directional lighting, particles, parry arc & hitbox cleanly every physics tick
	var base_e := infusion.get_light_energy() if _weapon_drawn else (1.05 if infusion.current_element != GameState.Element.NONE else 0.78)
	if state == State.DEFEATED:
		base_e = 0.45
	_sword_light.energy = lerpf(_sword_light.energy, base_e, 10.0 * delta)
	_sync_directional_nodes()
	_aim_arc_node.visible = (state != State.DEFEATED)
	if _aim_arc_node.visible:
		_aim_arc_node.queue_redraw()


func _start_combo_1(move_vec: Vector2) -> void:
	var mdir := _get_mouse_aim_dir()
	_update_facing_from_vec(mdir if mdir.length() > 0.1 else move_vec)
	_attack_buffer = 0.0
	GameState.spend_stamina(6.0)
	AudioManager.play("sword_whoosh_1", -3.0)
	_set_state(State.COMBO_1)
	_apply_sprite_mode(true, 0, 0.0)


func _start_parry(move_vec: Vector2) -> void:
	var mdir := _get_mouse_aim_dir()
	_update_facing_from_vec(mdir if mdir.length() > 0.1 else move_vec)
	_parry_buffer = 0.0
	_parry_elapsed = 0.0
	_parry_ring_alpha = 1.0
	_parry_fx.queue_redraw()
	AudioManager.play("parry_stance", -5.0)
	_set_state(State.PARRY_STANCE)
	_apply_sprite_mode(true, 0 if facing_view == FacingView.FRONT else 1, 0.0)


func _check_combat_transitions(move_vec: Vector2) -> bool:
	if _parry_buffer > 0.0:
		_start_parry(move_vec)
		return true
	if _attack_buffer > 0.0:
		_start_combo_1(move_vec)
		return true
	return false


func _input(event: InputEvent) -> void:
	if event is InputEventMouseMotion or event is InputEventMouseButton:
		_mouse_active = true


func _get_mouse_aim_dir() -> Vector2:
	if not _mouse_active:
		return aim_dir
	var to_mouse := get_global_mouse_position() - (global_position + Vector2(0.0, -24.0))
	if to_mouse.length_squared() < 9.0:
		return aim_dir
	return to_mouse.normalized()


func _handle_idle(move_vec: Vector2, delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 850.0 * delta)
	if _check_combat_transitions(move_vec):
		return
	if move_vec.length() > 0.1:
		_update_facing_from_vec(move_vec)
		_set_state(State.RUN)
		_apply_sprite_mode(false, 1, 0.0)
		return

	_idle_timer += delta
	var bob := sin(Time.get_ticks_msec() * 0.004) * 0.9

	# Keep facing last direction cleanly when stopping; relax gently to FRONT after 2.4s calm idle!
	if facing_view != FacingView.FRONT:
		_apply_sprite_mode(false, 0, bob)
		if _idle_timer >= 2.4:
			facing_view = FacingView.FRONT
			aim_dir = Vector2.DOWN
			_idle_timer = 0.0
			_idle_phase = 0
			_emit_hud_state()
		return

	# Sheathed front idle cycles smoothly: calm breathing -> Hair Brush (7f) -> rest -> Sleepy Yawn (8f)!
	if _idle_phase == 0:
		_weapon_drawn = false
		_hide_all_sprites()
		_hand_sword_pivot.visible = false
		_hand_sword_pivot_2.visible = false
		_hair_sprite.visible = true
		_hair_em.visible = true
		_hair_sprite.frame = 0
		_hair_em.frame = 0
		_hair_sprite.position.y = bob
		_hair_em.position.y = bob
		if _idle_timer >= 1.8:
			_idle_timer = 0.0
			_idle_anim_elapsed = 0.0
			_idle_phase = 1 if _idle_next_hair else 2
			_idle_next_hair = not _idle_next_hair
	elif _idle_phase == 1:
		# Hair-brushing (7 frames at ~6 FPS)
		_idle_anim_elapsed += delta
		var f_idx := int(_idle_anim_elapsed * 6.0)
		if f_idx >= 7:
			_idle_phase = 0
			_idle_timer = 0.0
		else:
			_weapon_drawn = false
			_hide_all_sprites()
			_hand_sword_pivot.visible = false
			_hand_sword_pivot_2.visible = false
			_hair_sprite.visible = true
			_hair_em.visible = true
			_hair_sprite.frame = f_idx
			_hair_em.frame = f_idx
			_hair_sprite.position.y = 0.0
			_hair_em.position.y = 0.0
	else:
		# Sleepy yawn (8 frames at ~6.5 FPS)
		_idle_anim_elapsed += delta
		var f_idx := int(_idle_anim_elapsed * 6.5)
		if f_idx >= 8:
			_idle_phase = 0
			_idle_timer = 0.0
		else:
			_weapon_drawn = false
			_hide_all_sprites()
			_hand_sword_pivot.visible = false
			_hand_sword_pivot_2.visible = false
			_yawn_sprite.visible = true
			_yawn_em.visible = true
			_yawn_sprite.frame = f_idx
			_yawn_em.frame = f_idx
			_yawn_sprite.position.y = 0.0
			_yawn_em.position.y = 0.0


func _handle_run(move_vec: Vector2, delta: float) -> void:
	if _check_combat_transitions(move_vec):
		return
	if move_vec.length() <= 0.1:
		_set_state(State.IDLE)
		_apply_sprite_mode(false, 0, 0.0)
		return
	var prev_view := facing_view
	_update_facing_from_vec(move_vec)
	if facing_view != prev_view:
		_emit_hud_state()

	var spd := WALK_SPEED * (1.12 if infusion.current_element == GameState.Element.LIGHTNING else 1.0)
	var target_vel := move_vec.normalized() * spd
	velocity = velocity.move_toward(target_vel, 1350.0 * delta)

	# Sync animation stride rate cleanly to actual ground travel speed!
	var speed_ratio := clampf(velocity.length() / WALK_SPEED, 0.55, 1.45)
	_walk_timer += delta * speed_ratio
	var f_walk := 1
	if facing_view in [FacingView.LEFT, FacingView.RIGHT]:
		# Frames 1..6 are pure continuous side walking stride (skip standing frame 0 & closed-feet frame 7!)
		f_walk = 1 + (int(_walk_timer * 10.5) % 6)
	else:
		# Frames 1..7 are continuous front/back stride
		f_walk = 1 + (int(_walk_timer * 10.5) % 7)
	_apply_sprite_mode(false, f_walk, 0.0)


func _handle_dash(move_vec: Vector2, _delta: float) -> void:
	var spd := DASH_SPEED * (1.2 if infusion.current_element == GameState.Element.LIGHTNING else 1.0)
	velocity = aim_dir * spd
	_apply_sprite_mode(false, 1, 0.0)
	if _state_timer >= 0.19:
		velocity *= 0.35
		_finish_action(move_vec)


func _handle_combo(move_vec: Vector2, delta: float, combo_num: int) -> void:
	var spd_mult := infusion.get_speed_multiplier()
	var t := _state_timer * spd_mult
	velocity = velocity.move_toward(Vector2.ZERO, 560.0 * delta)

	var dur := 0.28
	var dmg := 16.0 + infusion.get_damage_bonus()
	var knock := 90.0
	var lunge_spd := 85.0
	var f_atk := 0
	var active_hit := false

	match combo_num:
		1:
			dur = 0.28
			dmg = 16.0 + infusion.get_damage_bonus()
			knock = 90.0
			lunge_spd = 85.0
		2:
			dur = 0.29
			dmg = 20.0 + infusion.get_damage_bonus()
			knock = 115.0
			lunge_spd = 105.0
		3:
			dur = 0.38
			dmg = 28.0 + infusion.get_damage_bonus()
			knock = 165.0
			lunge_spd = 135.0

	var prog := clampf(t / maxf(dur, 0.01), 0.0, 1.0)
	if combo_num == 1:
		# Summon (0) -> Charge (1) -> Slash arc (2)
		f_atk = 0 if prog < 0.18 else (1 if prog < 0.38 else 2)
		active_hit = prog >= 0.35 and prog < 0.78
	elif combo_num == 2:
		# Peak crescent strike (3) -> Follow-through sweep (4)
		f_atk = 3 if prog < 0.48 else 4
		active_hit = prog >= 0.16 and prog < 0.72
	else:
		# Grand combo finisher: Dispersal burst (5) -> Spin arc (6) -> Settle stance (7)
		f_atk = 5 if prog < 0.26 else (6 if prog < 0.68 else 7)
		active_hit = prog >= 0.16 and prog < 0.64
		if prog >= 0.22 and not _wave_spawned:
			_wave_spawned = true
			_spawn_arcane_wave(dmg * 0.72)
			EventBus.screen_shake_requested.emit(3.0, 0.12)

	# Single crisp directional lunge right as the active slash frame strikes!
	if active_hit and not _lunge_applied:
		_lunge_applied = true
		velocity = aim_dir * lunge_spd

	_apply_sprite_mode(true, f_atk, 0.0)

	_hitbox.monitoring = active_hit
	if active_hit:
		_check_sword_hits(dmg, knock, combo_num == 3)

	if t >= dur:
		if _combo_queued and combo_num < 3:
			# Refresh mouse aim seamlessly between chained combo strikes!
			_update_facing_from_vec(_get_mouse_aim_dir())
			GameState.spend_stamina(6.0)
			if combo_num == 1:
				AudioManager.play("sword_whoosh_2", -2.5)
				_set_state(State.COMBO_2)
				_apply_sprite_mode(true, 3, 0.0)
			else:
				AudioManager.play("sword_whoosh_3", -1.5)
				_set_state(State.COMBO_3)
				_apply_sprite_mode(true, 5, 0.0)
		else:
			_finish_action(move_vec)


func _spawn_slash_arc(combo_num: int) -> void:
	var arc := SlashArc.new()
	var s_sign := -1.0 if combo_num == 2 else 1.0
	var rad_sc := 1.08 if combo_num == 3 else 0.88
	var is_back := facing_view == FacingView.BACK
	var offset_y := -36.0 if is_back else -16.0
	# Attach as child of witch so the slash stays locked cleanly to her hand/body & respects FRONT/BACK z_index!
	arc.setup(Vector2(0, offset_y) + aim_dir * 14.0, aim_dir, infusion.get_color(), s_sign, rad_sc, is_back)
	add_child(arc)


func _check_sword_hits(dmg: float, knock: float, is_finisher: bool) -> void:
	# Frame-accurate directional arc check (eliminates 1-frame Area2D overlap delay on fast mouse snaps!)
	var hit_center := global_position + Vector2(0.0, -14.0) + aim_dir * 30.0
	var hit_radius := 44.0 if is_finisher else 40.0
	var apply_mark := is_finisher or infusion.current_element != GameState.Element.NONE

	for node in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(node) or not node.has_method("take_hit"):
			continue
		var enemy_node := node as Node2D
		if enemy_node == null or _attack_hit_ids.has(enemy_node.get_instance_id()):
			continue
		if hit_center.distance_to(enemy_node.global_position + Vector2(0.0, -14.0)) <= hit_radius:
			_attack_hit_ids[enemy_node.get_instance_id()] = true
			enemy_node.take_hit(dmg, infusion.current_element, aim_dir * knock, apply_mark)
			EventBus.hitstop_requested.emit(0.04 if not is_finisher else 0.06)
			EventBus.screen_shake_requested.emit(2.0 if not is_finisher else 3.5, 0.08)


func _spawn_arcane_wave(dmg: float) -> void:
	var wave := ArcaneWave.new()
	wave.setup(global_position + Vector2(0, -24) + aim_dir * 26.0, aim_dir, infusion.current_element, dmg)
	get_parent().add_child(wave)


func _handle_parry(move_vec: Vector2, delta: float) -> void:
	_parry_elapsed += delta
	velocity = velocity.move_toward(Vector2.ZERO, 640.0 * delta)
	_apply_sprite_mode(true, 0 if facing_view == FacingView.FRONT else 1, 0.0)
	if _state_timer >= 0.28:
		_finish_action(move_vec)


func _handle_parry_counter(move_vec: Vector2, delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 520.0 * delta)
	var c_frame := 3 if _state_timer < 0.14 else 4
	if facing_view == FacingView.FRONT:
		c_frame = 6 if _state_timer < 0.14 else 7
	_apply_sprite_mode(true, c_frame, 0.0)
	if _state_timer >= 0.24:
		_finish_action(move_vec)


func _handle_infusing(move_vec: Vector2, delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 640.0 * delta)
	var i_frame := 1 if _state_timer < 0.24 else 0
	if facing_view == FacingView.FRONT:
		i_frame = 5 if _state_timer < 0.24 else 0
	_apply_sprite_mode(true, i_frame, -1.0 if _state_timer < 0.2 else 0.0)
	if not _infuse_applied and _state_timer >= 0.18:
		_infuse_applied = true
		infusion.infuse(_infuse_target_element, 14.0)
	if _state_timer >= 0.36:
		_finish_action(move_vec)


func _try_start_infusion(element: int) -> void:
	if not GameState.spend_cat_mana(20.0):
		EventBus.status_banner.emit("Không đủ Linh lực Mèo! Hãy Parry để hồi +25%", Color("#FFE066"))
		return
	_infuse_target_element = element
	_infuse_applied = false
	match element:
		GameState.Element.FIRE:
			AudioManager.play("infuse_fire", -2.0)
		GameState.Element.ICE:
			AudioManager.play("infuse_ice", -2.0)
		GameState.Element.LIGHTNING:
			AudioManager.play("infuse_lightning", -2.0)
	_set_state(State.INFUSING)


func is_defeated() -> bool:
	return state == State.DEFEATED


func _handle_hurt(move_vec: Vector2, delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 520.0 * delta)
	var dur := 0.42
	var prog := clampf(_state_timer / dur, 0.0, 1.0)
	# Play impact recoil frames 1 -> 2 -> 3 -> 4 -> 5 -> 6 cleanly!
	var f := clampi(1 + int(prog * 6.0), 1, 6)
	_show_skill_sprite(_hurt_sprite, _hurt_em, f, facing < 0.0)
	if _state_timer >= dur:
		_finish_action(move_vec)


func _handle_defeated(delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 480.0 * delta)
	var collapse_dur := 1.28
	var f := 7
	if _state_timer < collapse_dur:
		var prog := clampf(_state_timer / collapse_dur, 0.0, 1.0)
		f = clampi(int(prog * 8.0), 0, 7)
	else:
		# Gentle floating soul loop (frames 6 <-> 7) while lying knocked out on the grass!
		f = 6 if (int((_state_timer - collapse_dur) * 3.0) % 2 == 0) else 7
	_show_skill_sprite(_defeated_sprite, _defeated_em, f, facing < 0.0)

	# Auto-revive after 2.8s (or press Space after collapse finishes to revive early!)
	var quick_revive := _state_timer >= 1.55 and (Input.is_action_just_pressed("skill_e") or Input.is_action_just_pressed("dash"))
	if _state_timer >= 2.80 or quick_revive:
		GameState.revive_player()
		_invuln_timer = 1.50
		_parry_ring_alpha = 1.4
		_parry_fx.queue_redraw()
		AudioManager.play("infuse_ice", -2.5, 0.08)
		EventBus.screen_shake_requested.emit(2.5, 0.12)
		facing_view = FacingView.FRONT
		aim_dir = Vector2.DOWN
		_set_state(State.IDLE)


func receive_enemy_attack(damage: float, attacker: Node2D) -> bool:
	if state == State.DEFEATED:
		return false

	if state == State.PARRY_STANCE and _parry_elapsed <= PERFECT_PARRY_WINDOW:
		GameState.parry_count += 1
		GameState.add_cat_mana(25.0)
		AudioManager.play("parry_clang", -0.5, 0.03)
		EventBus.hitstop_requested.emit(0.07)
		EventBus.screen_shake_requested.emit(5.0, 0.16)
		EventBus.parry_success.emit(global_position + Vector2(0, -28.0) + aim_dir * 20.0)
		EventBus.status_banner.emit("PHẢN KIẾM! +25% Linh lực Mèo", Color("#FFF1A8"))

		var ft := FloatingText.new()
		ft.setup("PARRY!", Color("#FFF1A8"), global_position + Vector2(0, -72.0), 0.9)
		get_parent().add_child(ft)

		_parry_ring_alpha = 1.6
		_parry_fx.queue_redraw()
		_invuln_timer = 0.35
		if attacker and attacker.has_method("apply_parry_stun"):
			var kb := (attacker.global_position - global_position).normalized() * 150.0
			attacker.apply_parry_stun(kb)
		_set_state(State.PARRY_COUNTER)
		return true

	if _invuln_timer > 0.0:
		return false

	GameState.damage_player(damage)
	AudioManager.play("hit_thud", -2.0)
	var ft := FloatingText.new()
	ft.setup("-%d" % int(damage), Color("#FF6B6B"), global_position + Vector2(0, -68.0), 0.75)
	get_parent().add_child(ft)

	if attacker:
		var push_dir := (global_position - attacker.global_position).normalized()
		if push_dir.length_squared() < 0.01:
			push_dir = Vector2(-facing, 0.0)
		# Face toward attacker so recoil animation leans naturally away from the impact!
		if absf(attacker.global_position.x - global_position.x) > 4.0:
			facing = 1.0 if attacker.global_position.x >= global_position.x else -1.0
		velocity = push_dir * (145.0 if GameState.hp <= 0.0 else 125.0)

	if GameState.hp <= 0.0:
		_invuln_timer = 3.20
		_hurt_flash_timer = 0.22
		EventBus.hitstop_requested.emit(0.08)
		EventBus.screen_shake_requested.emit(6.0, 0.24)
		EventBus.status_banner.emit("Ngã gục! Đèn Tinh Linh đang hồi sinh... (Space để đứng dậy nhanh)", Color("#FFB3C6"))
		_set_state(State.DEFEATED)
		_show_skill_sprite(_defeated_sprite, _defeated_em, 0, facing < 0.0)
	else:
		_invuln_timer = 0.75
		_hurt_flash_timer = 0.16
		EventBus.hitstop_requested.emit(0.035)
		EventBus.screen_shake_requested.emit(3.5, 0.12)
		_set_state(State.HURT)
		_show_skill_sprite(_hurt_sprite, _hurt_em, 1, facing < 0.0)
	return false


func _on_blade_infused(_element_name: String, _duration: float) -> void:
	var col := infusion.get_color()
	_sword_light.color = col
	_sword_light.texture_scale = 1.25
	_atk_em_mat.set_shader_parameter("tint_color", col)
	_atk_em_mat.set_shader_parameter("tint_strength", 0.92)
	_atk_em_mat.set_shader_parameter("emission_energy", 2.25)
	_skill_em_mat.set_shader_parameter("tint_color", col)
	_skill_em_mat.set_shader_parameter("tint_strength", 0.88)
	_skill_em_mat.set_shader_parameter("emission_energy", 2.25)
	_walk_em_mat.set_shader_parameter("tint_color", col)
	_walk_em_mat.set_shader_parameter("tint_strength", 0.55)
	_front_em_mat.set_shader_parameter("tint_color", col)
	_front_em_mat.set_shader_parameter("tint_strength", 0.38)
	_hand_sword_em_mat.set_shader_parameter("tint_color", col)
	_hand_sword_em_mat.set_shader_parameter("tint_strength", 0.92)
	_hand_sword_em_mat.set_shader_parameter("emission_energy", 2.25)
	_blade_particles.emitting = true
	var pm: ParticleProcessMaterial = _blade_particles.process_material
	pm.color = Color(col.r * 1.6, col.g * 1.6, col.b * 1.6, 0.95)
	EventBus.status_banner.emit("Tráng Kiếm: " + GameState.ELEMENT_NAMES[infusion.current_element], col)


func _on_blade_infusion_ended() -> void:
	var def_col := Color("#4CE0E8")
	_sword_light.color = def_col
	_sword_light.texture_scale = 0.85
	_atk_em_mat.set_shader_parameter("tint_strength", 0.0)
	_atk_em_mat.set_shader_parameter("emission_energy", 1.85)
	_skill_em_mat.set_shader_parameter("tint_strength", 0.0)
	_skill_em_mat.set_shader_parameter("emission_energy", 1.85)
	_walk_em_mat.set_shader_parameter("tint_strength", 0.0)
	_front_em_mat.set_shader_parameter("tint_strength", 0.0)
	_hand_sword_em_mat.set_shader_parameter("tint_strength", 0.0)
	_hand_sword_em_mat.set_shader_parameter("emission_energy", 1.9)
	_blade_particles.emitting = false


func _tick_skill_cooldowns(delta: float) -> void:
	_cd_q = maxf(_cd_q - delta, 0.0)
	_cd_w = maxf(_cd_w - delta, 0.0)
	_cd_e = maxf(_cd_e - delta, 0.0)
	_cd_r = maxf(_cd_r - delta, 0.0)
	_cd_ult = maxf(_cd_ult - delta, 0.0)
	EventBus.skill_cooldown_updated.emit("q", _cd_q, SKILL_CD_Q)
	EventBus.skill_cooldown_updated.emit("w", _cd_w, SKILL_CD_W)
	EventBus.skill_cooldown_updated.emit("e", _cd_e, SKILL_CD_E)
	EventBus.skill_cooldown_updated.emit("r", _cd_r, SKILL_CD_R)
	EventBus.skill_cooldown_updated.emit("ult", _cd_ult, SKILL_CD_ULT)


func _show_skill_sprite(sprite: Sprite2D, em: Sprite2D, frame_idx: int, flip_left: bool, offset_y: float = 0.0) -> void:
	_hide_all_sprites()
	_hand_sword_pivot.visible = false
	_hand_sword_pivot_2.visible = false
	sprite.visible = true
	em.visible = true
	sprite.frame = clampi(frame_idx, 0, 7)
	em.frame = sprite.frame
	sprite.flip_h = flip_left
	em.flip_h = flip_left
	sprite.position.y = offset_y
	em.position.y = offset_y


func _find_skill_target_pos(fallback_dist: float) -> Vector2:
	var target: Vector2
	if _mouse_active:
		target = get_global_mouse_position()
	else:
		target = global_position + aim_dir * fallback_dist
		var best_dist := 240.0
		for node in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(node):
				continue
			var enemy_node := node as Node2D
			if enemy_node == null:
				continue
			var d := global_position.distance_to(enemy_node.global_position)
			if d < best_dist:
				best_dist = d
				target = enemy_node.global_position
	target.x = clampf(target.x, BOUNDS_MIN.x + 28.0, BOUNDS_MAX.x - 28.0)
	target.y = clampf(target.y, BOUNDS_MIN.y + 18.0, BOUNDS_MAX.y - 12.0)
	return target


func _try_cast_skill_q(_move_vec: Vector2) -> bool:
	if _cd_q > 0.0:
		return false
	if not GameState.spend_stamina(8.0):
		return false
	_update_facing_from_vec(_get_mouse_aim_dir())
	_cd_q = SKILL_CD_Q
	AudioManager.play("sword_whoosh_1", -1.5, 0.08)
	_set_state(State.SKILL_Q)
	return true


func _handle_skill_q(move_vec: Vector2, delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 620.0 * delta)
	var prog := clampf(_state_timer / 0.42, 0.0, 1.0)
	var f := clampi(int(prog * 5.0), 0, 4)
	_show_skill_sprite(_skill_q_sprite, _skill_q_em, f, facing < 0.0)
	if not _skill_action_done and _state_timer >= 0.14:
		_skill_action_done = true
		var dmg := BASE_ATK * 1.00 + infusion.get_damage_bonus()
		var proj := AstralBladeProjectile.new()
		var spawn_p := global_position + Vector2(0, -28) + aim_dir * 24.0
		proj.setup(spawn_p, aim_dir, infusion.current_element, dmg)
		get_parent().add_child(proj)
		AudioManager.play("sword_whoosh_2", -1.0, 0.06)
		EventBus.screen_shake_requested.emit(2.2, 0.08)
	if _state_timer >= 0.42:
		_finish_action(move_vec)


func _try_cast_skill_w() -> bool:
	if _cd_w > 0.0:
		return false
	if not GameState.spend_stamina(14.0):
		return false
	_update_facing_from_vec(_get_mouse_aim_dir())
	_cd_w = SKILL_CD_W
	AudioManager.play("sword_whoosh_3", -1.0, 0.05)
	_set_state(State.SKILL_W)
	return true


func _handle_skill_w(move_vec: Vector2, delta: float) -> void:
	# Allow subtle combat momentum drift during spin slash instead of rigid full-stop!
	var drift := move_vec.normalized() * 34.0 if move_vec.length() > 0.1 else Vector2.ZERO
	velocity = velocity.move_toward(drift, 540.0 * delta)
	var prog := clampf(_state_timer / 0.56, 0.0, 1.0)
	var f := clampi(int(prog * 8.0), 0, 7)
	_show_skill_sprite(_skill_w_sprite, _skill_w_em, f, facing < 0.0)
	if not _skill_action_done and _state_timer >= 0.16:
		_skill_action_done = true
		_moon_ring_prog = 0.0
		_moon_ring_node.queue_redraw()
		var dmg := BASE_ATK * 1.50 + infusion.get_damage_bonus()
		var hit_any := false
		for node in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(node) or not node.has_method("take_hit"):
				continue
			var enemy_node := node as Node2D
			if enemy_node == null:
				continue
			var d := global_position.distance_to(enemy_node.global_position)
			if d <= 78.0:
				hit_any = true
				var dir: Vector2 = (enemy_node.global_position - global_position).normalized()
				if dir.length_squared() < 0.01:
					dir = Vector2.RIGHT * facing
				enemy_node.take_hit(dmg, infusion.current_element, dir * 225.0, true)
		EventBus.screen_shake_requested.emit(4.2 if hit_any else 2.5, 0.14)
		if hit_any:
			EventBus.hitstop_requested.emit(0.05)
			AudioManager.play("parry_clang", -4.0, 0.12)
	if _state_timer >= 0.56:
		_finish_action(move_vec)


func _try_cast_skill_e(move_vec: Vector2) -> bool:
	if _cd_e > 0.0:
		return false
	if not GameState.spend_stamina(12.0):
		return false
	var blink_dir := move_vec.normalized() if move_vec.length() > 0.1 else _get_mouse_aim_dir()
	_update_facing_from_vec(blink_dir)
	_cd_e = SKILL_CD_E
	_invuln_timer = 0.36
	var origin := global_position
	var dest := origin + blink_dir * 96.0
	dest.x = clampf(dest.x, BOUNDS_MIN.x, BOUNDS_MAX.x)
	dest.y = clampf(dest.y, BOUNDS_MIN.y, BOUNDS_MAX.y)
	var mid := origin.lerp(dest, 0.5)

	# Leave fading afterimage ghosts behind!
	var g1 := StarBlinkGhost.new()
	g1.setup(origin, facing < 0.0, infusion.current_element, 5, 0.52, true)
	get_parent().add_child(g1)
	var g2 := StarBlinkGhost.new()
	g2.setup(mid, facing < 0.0, infusion.current_element, 5, 0.30, false)
	get_parent().add_child(g2)

	global_position = dest
	AudioManager.play("dash", -1.5, 0.12)
	EventBus.screen_shake_requested.emit(1.6, 0.07)
	_set_state(State.SKILL_E)
	return true


func _handle_skill_e(move_vec: Vector2, delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 720.0 * delta)
	var f := 5 if _state_timer < 0.10 else 4
	_show_skill_sprite(_skill_blink_sprite, _skill_blink_em, f, facing < 0.0)
	if _state_timer >= 0.20:
		_finish_action(move_vec)


func _try_cast_skill_r(_move_vec: Vector2) -> bool:
	if _cd_r > 0.0:
		return false
	if not GameState.spend_stamina(18.0):
		return false
	_update_facing_from_vec(_get_mouse_aim_dir())
	_cd_r = SKILL_CD_R
	AudioManager.play("infuse_ice", -2.0, 0.05)
	_set_state(State.SKILL_R)
	return true


func _handle_skill_r(move_vec: Vector2, delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 640.0 * delta)
	var prog := clampf(_state_timer / 0.62, 0.0, 1.0)
	var f := clampi(int(prog * 8.0), 0, 7)
	_show_skill_sprite(_skill_r_sprite, _skill_r_em, f, facing < 0.0)
	if not _skill_action_done and _state_timer >= 0.16:
		_skill_action_done = true
		var target_pos := _find_skill_target_pos(108.0)
		var total_dmg := BASE_ATK * 2.50 + infusion.get_damage_bonus() * 1.5
		var zone := FallingStarsZone.new()
		zone.setup(target_pos, infusion.current_element, total_dmg)
		get_parent().add_child(zone)
		EventBus.status_banner.emit("MƯA SAO (R)!", Color("#8EC5FF"))
	if _state_timer >= 0.62:
		_finish_action(move_vec)


func _try_cast_skill_ult() -> bool:
	if _cd_ult > 0.0:
		return false
	if not GameState.spend_cat_mana(SKILL_MANA_ULT):
		EventBus.status_banner.emit("Cần %d Linh lực Mèo để tung Ultimate! (Parry hồi +25)" % int(SKILL_MANA_ULT), Color("#FFE066"))
		return false
	_cd_ult = SKILL_CD_ULT
	_invuln_timer = 1.45
	AudioManager.play("infuse_lightning", -0.5, 0.02)
	EventBus.status_banner.emit("THIÊN HÀ DIỆT THẾ — ASTRAL APOCALYPSE!", Color("#D6C8FF"))
	_set_state(State.SKILL_ULT)
	return true


func _handle_skill_ult(move_vec: Vector2, delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 700.0 * delta)
	var dur := 1.25
	var f := 1
	var lift_y := 0.0
	if _state_timer < 0.22:
		f = 1
		lift_y = -(_state_timer / 0.22) * 18.0
	elif _state_timer < 0.90:
		f = 6  # Levitating ascending pose!
		lift_y = -18.0 - sin((_state_timer - 0.22) * 4.5) * 8.0
	else:
		f = 7  # Glowing aura descent!
		var down := clampf((_state_timer - 0.90) / (dur - 0.90), 0.0, 1.0)
		lift_y = lerpf(-18.0, 0.0, down)

	_lift_y = lift_y
	_show_skill_sprite(_skill_blink_sprite, _skill_blink_em, f, facing < 0.0, lift_y)

	if not _skill_action_done and _state_timer >= 0.14:
		_skill_action_done = true
		var center_pos := Vector2(320.0, 232.0)
		var total_dmg := BASE_ATK * 5.00 + infusion.get_damage_bonus() * 2.5
		var ult := AstralApocalypseVFX.new()
		ult.setup(center_pos, infusion.current_element, total_dmg)
		get_parent().add_child(ult)
		EventBus.screen_shake_requested.emit(4.5, 0.35)

	if _state_timer >= dur:
		_lift_y = 0.0
		_finish_action(move_vec)


func _draw_ground_aim_arc() -> void:
	var mdir := _get_mouse_aim_dir()
	var ang := mdir.angle()
	var col := Color("#8AB8FF") if infusion.current_element == GameState.Element.NONE else infusion.get_color()
	var alpha := 0.52 if _weapon_drawn else 0.30
	var arc_col := Color(col.r * 1.4, col.g * 1.4, col.b * 1.7, alpha)
	# Subtle perspective crescent + tiny pointer chevron under feet aligned to mouse aim
	var rx := 22.0
	var ry := 9.0
	var pts := PackedVector2Array()
	for i in range(9):
		var a := ang - 0.45 + 0.90 * (float(i) / 8.0)
		pts.append(Vector2(cos(a) * rx, sin(a) * ry))
	_aim_arc_node.draw_polyline(pts, arc_col, 1.6)
	var tip := Vector2(cos(ang) * (rx + 5.0), sin(ang) * (ry + 2.5))
	var side_l := Vector2(cos(ang - 0.20) * (rx + 0.5), sin(ang - 0.20) * (ry + 0.3))
	var side_r := Vector2(cos(ang + 0.20) * (rx + 0.5), sin(ang + 0.20) * (ry + 0.3))
	_aim_arc_node.draw_colored_polygon(PackedVector2Array([tip, side_l, side_r]), Color(1.5, 1.6, 2.0, alpha * 1.15))


func _draw_moon_slash_ring() -> void:
	if _moon_ring_prog >= 1.0:
		return
	var fade := 1.0 - _moon_ring_prog
	var col := Color("#88A8FF") if infusion.current_element == GameState.Element.NONE else infusion.get_color()
	var hdr := Color(col.r * 1.85, col.g * 1.75, col.b * 2.2, fade * 0.92)
	var rad := 26.0 + _moon_ring_prog * 58.0
	var pts := PackedVector2Array()
	for i in range(36):
		var a := TAU * float(i) / 36.0
		pts.append(Vector2(cos(a) * rad, sin(a) * rad * 0.56))
	pts.append(pts[0])
	_moon_ring_node.draw_polyline(pts, hdr, 5.5 * fade + 1.0)
	_moon_ring_node.draw_polyline(pts, Color(1.8, 1.85, 2.2, fade), 1.8 * fade + 0.5)


func _draw_parry_shield() -> void:
	if _parry_ring_alpha <= 0.02:
		return
	var col := infusion.get_color()
	var hdr := Color(col.r * 1.7 + 0.5, col.g * 1.7 + 0.5, col.b * 1.7 + 0.5, clampf(_parry_ring_alpha, 0.0, 1.0))
	var center_a := aim_dir.angle()
	_parry_fx.draw_arc(Vector2.ZERO, 24.0, center_a - PI * 0.45, center_a + PI * 0.45, 18, hdr, 3.0)
	_parry_fx.draw_arc(Vector2.ZERO, 18.0, center_a - PI * 0.4, center_a + PI * 0.4, 14, Color(1.5, 1.5, 1.4, _parry_ring_alpha * 0.7), 1.5)
