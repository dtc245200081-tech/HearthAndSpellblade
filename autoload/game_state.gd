extends Node
## Core Game State for Phase 0-1 Prototype

enum Element { NONE, FIRE, ICE, LIGHTNING }

const ELEMENT_NAMES := {
	Element.NONE: "Arcane",
	Element.FIRE: "Lửa (Fire)",
	Element.ICE: "Băng (Ice)",
	Element.LIGHTNING: "Sét (Lightning)",
}

const ELEMENT_COLORS := {
	Element.NONE: Color("#4CE0E8"),
	Element.FIRE: Color("#FF7B29"),
	Element.ICE: Color("#63D2FF"),
	Element.LIGHTNING: Color("#B975FF"),
}

const ELEMENT_LIGHT_ENERGY := {
	Element.NONE: 1.15,
	Element.FIRE: 1.85,
	Element.ICE: 1.55,
	Element.LIGHTNING: 1.75,
}

const ITEM_LABELS := {
	"mushroom_fresh": "Nấm Tươi",
	"mushroom_roasted": "Nấm Nướng Thơm",
	"mushroom_chilled": "Nấm Ướp Lạnh",
	"mushroom_lightning": "Nấm Tĩnh Điện",
}

var max_hp: float = 100.0
var hp: float = 100.0
var max_stamina: float = 100.0
var stamina: float = 100.0
var max_cat_mana: float = 100.0
var cat_mana: float = 100.0

var current_element: int = Element.NONE
var inventory: Dictionary = {
	"mushroom_fresh": 0,
	"mushroom_roasted": 0,
	"mushroom_chilled": 0,
	"mushroom_lightning": 0,
}

var parry_count: int = 0
var kill_count: int = 0


func element_key(el: int) -> String:
	match el:
		Element.FIRE:
			return "FIRE"
		Element.ICE:
			return "ICE"
		Element.LIGHTNING:
			return "LIGHTNING"
		_:
			return "NONE"


func add_cat_mana(amount: float) -> void:
	cat_mana = clampf(cat_mana + amount, 0.0, max_cat_mana)
	EventBus.cat_mana_changed.emit(cat_mana, max_cat_mana)


func spend_cat_mana(amount: float) -> bool:
	if cat_mana < amount:
		return false
	cat_mana = clampf(cat_mana - amount, 0.0, max_cat_mana)
	EventBus.cat_mana_changed.emit(cat_mana, max_cat_mana)
	return true


func add_stamina(amount: float) -> void:
	stamina = clampf(stamina + amount, 0.0, max_stamina)
	EventBus.player_stats_changed.emit(hp, max_hp, stamina, max_stamina)


func spend_stamina(amount: float) -> bool:
	if stamina < amount:
		return false
	stamina = clampf(stamina - amount, 0.0, max_stamina)
	EventBus.player_stats_changed.emit(hp, max_hp, stamina, max_stamina)
	return true


func damage_player(amount: float) -> void:
	if hp <= 0.0:
		return
	hp = clampf(hp - amount, 0.0, max_hp)
	EventBus.player_stats_changed.emit(hp, max_hp, stamina, max_stamina)
	if hp <= 0.0:
		EventBus.player_defeated.emit()


func revive_player() -> void:
	hp = max_hp
	stamina = max_stamina
	EventBus.player_stats_changed.emit(hp, max_hp, stamina, max_stamina)
	EventBus.player_revived.emit()
	EventBus.status_banner.emit("Hồi phục tại Đèn Tinh Linh!", Color("#7CE0C3"))


func add_item(item_id: String, amount: int = 1) -> void:
	inventory[item_id] = int(inventory.get(item_id, 0)) + amount
	EventBus.item_collected.emit(item_id, inventory[item_id])
