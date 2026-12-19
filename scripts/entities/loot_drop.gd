class_name LootDrop
extends Node2D
## Elemental Harvest mushroom drop with bounce physics and glowing aura

var item_id: String = "mushroom_fresh"
var vel: Vector2 = Vector2.ZERO
var ground_y: float = 288.0
var _age: float = 0.0
var _sprite: Sprite2D
var _collected: bool = false


func setup(p_item_id: String, p_pos: Vector2, p_ground_y: float) -> void:
	add_to_group("loot")
	item_id = p_item_id
	global_position = p_pos
	ground_y = p_ground_y
	vel = Vector2(randf_range(-52.0, 52.0), randf_range(-145.0, -105.0))

	_sprite = Sprite2D.new()
	var path := "res://assets/sprites/items/%s.png" % item_id
	if ResourceLoader.exists(path):
		_sprite.texture = load(path)
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var mat := CanvasItemMaterial.new()
	mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	_sprite.material = mat
	add_child(_sprite)

	# Tiny subtle colored glow dot
	var glow_col := Color("#E8D8C0")
	match item_id:
		"mushroom_roasted":
			glow_col = Color("#FF7B29")
		"mushroom_chilled":
			glow_col = Color("#63D2FF")
		"mushroom_lightning":
			glow_col = Color("#B975FF")
	var l := PointLight2D.new()
	l.texture = load("res://assets/sprites/environment/light_radial.png")
	l.color = glow_col
	l.energy = 0.65
	l.texture_scale = 0.28
	add_child(l)


func _process(delta: float) -> void:
	if _collected:
		return
	_age += delta
	if global_position.y < ground_y - 7.0 or vel.y < 0.0:
		vel.y += 420.0 * delta
		global_position += vel * delta
		if global_position.y >= ground_y - 7.0:
			global_position.y = ground_y - 7.0
			vel.y = -absf(vel.y) * 0.35
			vel.x *= 0.55
			if absf(vel.y) < 18.0:
				vel = Vector2.ZERO
	else:
		_sprite.position.y = sin(_age * 4.5) * 2.0

	global_position.x = clampf(global_position.x, 24.0, 616.0)

	# Auto-pickup when player walks nearby
	if _age > 0.28:
		var players := get_tree().get_nodes_in_group("player")
		if players.size() > 0:
			var p: Node2D = players[0]
			var dist := global_position.distance_to(p.global_position + Vector2(0, -24))
			if dist < 52.0:
				global_position = global_position.move_toward(p.global_position + Vector2(0, -24), 190.0 * delta)
			if dist < 24.0:
				_collect()


func is_ready_for_pickup() -> bool:
	return not _collected and _age > 0.30


func collect_by_cat() -> void:
	if not _collected:
		_collect()


func _collect() -> void:
	_collected = true
	GameState.add_item(item_id, 1)
	AudioManager.play("pickup", -4.0, 0.08)
	var ft := FloatingText.new()
	var col := Color("#F4EEDB")
	match item_id:
		"mushroom_roasted":
			col = Color("#FFA45B")
		"mushroom_chilled":
			col = Color("#8CE8FF")
		"mushroom_lightning":
			col = Color("#D3A6FF")
	ft.setup("+1 " + str(GameState.ITEM_LABELS.get(item_id, item_id)), col, global_position + Vector2(0, -14), 0.95)
	get_parent().add_child(ft)
	queue_free()
