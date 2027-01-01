-- Compiles a build spec (builds/<slug>.json) with headless Path of Building.
-- Usage: tools/pob/run.sh <abs path>/tools/pob/compile.lua <abs spec.json> <abs out dir>
-- Writes <out>/<slug>.json (checked result), <out>/<slug>.<stage>.xml (one PoB build per
-- stage, at that stage's level) and <out>/<slug>.xml (all stages as loadouts).
local lib = require "lib"

local specPath, outDir = ...
if not specPath or not outDir then
	error("usage: compile.lua <spec.json> <out dir>")
end
local def = lib.readJSON(specPath)
local slug = def.slug or specPath:match("([^/]+)%.json$")
if specPath == outDir .. "/" .. slug .. ".json" then
	error("the output folder would overwrite the spec file; choose another output folder")
end

-- Attribute choices made for travel nodes, kept stable across stages: nodeId -> "Strength" etc.
local attributeChoices = {}
-- Order in which every passive was first allocated: list of node ids, and id -> stage index.
local allocationOrder, allocationStage = {}, {}

local function push(list, text) list[#list + 1] = text end

-- Character level from which each support gem tier can drop.
local SUPPORT_TIER_LEVEL = { 1, 16, 33, 45, 55 }

local function gemLine(name, level, quality)
	return string.format("%s %d/%d  1", name, level or 1, quality or 0)
end

local function supportEntry(support)
	if type(support) == "string" then return { gem = support } end
	return support
end

local function describeGem(gemInstance)
	local effect = gemInstance.gemData and gemInstance.gemData.grantedEffect or gemInstance.grantedEffect
	return {
		name = gemInstance.nameSpec,
		level = gemInstance.level,
		quality = gemInstance.quality,
		support = effect and effect.support or false,
		game_id = gemInstance.gemData and gemInstance.gemData.gameId or nil,
		req_level = gemInstance.reqLevel,
		req_str = gemInstance.reqStr, req_dex = gemInstance.reqDex, req_int = gemInstance.reqInt,
		error = gemInstance.errMsg and lib.stripColour(gemInstance.errMsg) or nil,
		from_tree = gemInstance.fromTree or nil,
		from_item = gemInstance.fromItem or nil,
		tier = gemInstance.gemData and gemInstance.gemData.Tier or nil,
		colour = effect and ({ "Strength", "Dexterity", "Intelligence" })[effect.color] or nil,
		gem_type = gemInstance.gemData and gemInstance.gemData.gemType or nil,
		lineage = gemInstance.gemData and gemInstance.gemData.gemType == "Lineage" or nil,
	}
end

local function frame()
	build.buildFlag = true
	runCallback("OnFrame")
end

-- The opening hit is measured against a normal monster of at most this level (a Tier 15 map).
local OPENING_MAX_ENEMY_LEVEL = 79
-- Enemy debuffs a config can set, besides the conditionEnemy* and enemyCondition* boxes and
-- the *OnEnemy counts.
local OPENING_CLEARED = {
	multiplierWitheredStackCount = true, multiplierArmourBreak = true,
	multiplierEnemyAffectedByGraspingVines = true,
	multiplierFaerieFireStackCount = true, conditionBleedAggravated = true,
	multiplierIncisionStackCount = true, multiplierRuptureStacks = true,
	multiplierCorrosionStackCount = true, multiplierEnsnaredStackCount = true,
	enemyMultiplierEnemyPresenceSeconds = true,
}

local function replaceContents(target, source)
	for key in pairs(target) do target[key] = nil end
	for key, value in pairs(source) do target[key] = value end
end

-- The main skill (and its minion) against a normal monster nothing has touched yet: the
-- stage's config without enemy debuffs, plus the stage's "opening_config" (what is true
-- before the first hit). The config is put back afterwards, even if the calculation fails (the
-- stage file is saved either way), so call this once every boss figure has been read.
local function measureOpening(stage)
	local configTab = build.configTab
	local configSet = configTab.configSets[configTab.activeConfigSetId]
	local input, placeholder = configSet.input, configSet.placeholder
	local savedInput, savedPlaceholder = copyTable(input, true), copyTable(placeholder, true)

	local ok, opening = xpcall(function()
		for key in pairs(savedInput) do
			if key:match("^conditionEnemy") or key:match("^enemyCondition") or key:match("OnEnemy$")
					or OPENING_CLEARED[key] then
				input[key] = nil
			end
		end
		local enemyLevel = math.min(stage.level, OPENING_MAX_ENEMY_LEVEL)
		input.enemyIsBoss = "None"
		input.enemyLevel = enemyLevel
		for key, value in pairs(stage.opening_config or {}) do input[key] = value end
		configTab:BuildModList()
		frame()

		local function figure(value)
			if type(value) ~= "number" or value ~= value or value == math.huge or value == -math.huge then return 0 end
			return math.floor(value * 100 + 0.5) / 100
		end
		local output = build.calcsTab.mainOutput or {}
		local minion = output.Minion or {}
		-- HitSpeed, where Path of Building sets it, is the rate it uses for damage per second.
		-- TotalDotDPS is the skill's own damage over time plus every ailment.
		return {
			enemy_level = enemyLevel, enemy_life = data.monsterLifeTable[enemyLevel],
			average = figure(output.AverageDamage), speed = figure(output.HitSpeed or output.Speed),
			dot = figure(output.TotalDotDPS),
			minion_average = figure(minion.AverageDamage), minion_speed = figure(minion.HitSpeed or minion.Speed),
			minion_dot = figure(minion.TotalDotDPS),
		}
	end, debug.traceback)

	replaceContents(input, savedInput)
	replaceContents(placeholder, savedPlaceholder)
	configTab:BuildModList()
	frame()
	if not ok then error(opening, 0) end
	return opening
end

-- Applies stages 1..stageIndex of the tree, and the skills, gear and config of stage
-- stageIndex, to the active loadout. Returns the result table for that stage.
local function applyStage(stageIndex, record)
	local stage = def.stages[stageIndex]
	local res = { id = stage.id, label = stage.label, level = stage.level, errors = {}, warnings = {} }
	local spec = build.spec

	build.characterLevel = stage.level
	build.characterLevelAutoMode = false
	if build.controls and build.controls.characterLevel then
		build.controls.characterLevel:SetText(tostring(stage.level))
	end

	local classId, ascendId = lib.findClass(spec.tree, def.class, def.ascendancy)
	if not classId then
		push(res.errors, "unknown class '" .. tostring(def.class) .. "'")
		return res
	end
	spec:SelectClass(classId)
	local ascendName
	if def.ascendancy and def.ascendancy ~= "" then
		if not ascendId then
			push(res.errors, "unknown ascendancy '" .. def.ascendancy .. "' for " .. def.class)
		else
			spec:SelectAscendClass(ascendId)
			ascendName = spec.tree.classes[classId].classes[ascendId].name
		end
	end
	spec:BuildAllDependsAndPaths()

	-- Passives: replay every stage up to this one, in order.
	local newAttributeNodes = {}
	for s = 1, stageIndex do
		local st = def.stages[s]
		local lists = {
			{ refs = st.passives or {}, asc = nil, what = "passive" },
			{ refs = st.ascendancy or {}, asc = ascendName, what = "ascendancy passive" },
			{ refs = st.quest or {}, asc = nil, what = "quest reward" },
		}
		for _, list in ipairs(lists) do
			for _, ref in ipairs(list.refs) do
				local nodeRef, attr, choice = ref, nil, nil
				if type(ref) == "table" then nodeRef, attr, choice = ref.node, ref.attr, ref.choice end
				local node, err = lib.resolveNode(spec, nodeRef, list.asc)
				if not node then
					if s == stageIndex then push(res.errors, st.id .. " " .. list.what .. ": " .. err) end
				else
					local added, allocErr = lib.allocate(spec, node)
					if not added then
						if s == stageIndex then
							push(res.errors, string.format("%s %s '%s' (#%d): %s", st.id, list.what, tostring(node.dn), node.id, allocErr))
						end
					else
						for _, addedNode in ipairs(added) do
							if record and not allocationStage[addedNode.id] then
								allocationStage[addedNode.id] = s
								push(allocationOrder, addedNode.id)
							end
							if addedNode.isAttribute then
								if attributeChoices[addedNode.id] then
									lib.setAttribute(spec, addedNode, attributeChoices[addedNode.id])
								else
									lib.setAttribute(spec, addedNode, def.default_attribute or "Strength")
									if s == stageIndex then push(newAttributeNodes, addedNode.id) end
								end
							end
						end
						if attr then
							if node.isAttribute then
								local ok, fullName = lib.setAttribute(spec, node, attr)
								if ok then attributeChoices[node.id] = fullName
								elseif s == stageIndex then push(res.errors, "unknown attribute '" .. attr .. "' on #" .. node.id) end
							elseif s == stageIndex then
								push(res.errors, string.format("'%s' (#%d) is not an attribute node", tostring(node.dn), node.id))
							end
						end
						if choice then
							local ok, choiceErr = lib.setChoice(spec, node, choice)
							if not ok and s == stageIndex then
								push(res.errors, string.format("%s '%s': no choice '%s' (%s)", list.what, tostring(node.dn), choice, tostring(choiceErr)))
							end
						end
					end
				end
			end
		end
	end
	spec:BuildAllDependsAndPaths()
	frame()

	-- Gear
	local itemsTab = build.itemsTab
	res.items = {}
	for _, gear in ipairs(stage.gear or {}) do
		local entry = { slot = gear.slot, note = gear.note, advice = gear.advice, unsupported = {} }
		push(res.items, entry)
		local slot = itemsTab.slots[gear.slot]
		if not slot then
			push(res.errors, "unknown gear slot '" .. tostring(gear.slot) .. "'")
		elseif gear.item then
			local ok, item = pcall(function() return new("Item"):Item(gear.item) end)
			if not ok or not item or not item.base then
				push(res.errors, string.format("gear in %s: item text not understood (unknown base type or unique name): %s",
					gear.slot, tostring(gear.item):gsub("\n", " | "):sub(1, 120)))
			else
				itemsTab:AddItem(item, true)
				if not itemsTab:IsItemValidForSlot(item, gear.slot) then
					push(res.errors, string.format("gear in %s: '%s' (%s) cannot go in that slot", gear.slot, item.name, tostring(item.baseName)))
				else
					slot:SetSelItemId(item.id)
				end
				entry.name = lib.stripColour(item.name)
				entry.base = item.baseName
				entry.rarity = item.rarity
				entry.type = item.type
				entry.raw = gear.item
				for _, listName in ipairs({ "enchantModLines", "runeModLines", "implicitModLines", "explicitModLines" }) do
					for _, modLine in ipairs(item[listName] or {}) do
						if modLine.extra or not modLine.modList or #modLine.modList == 0 then
							push(entry.unsupported, modLine.line)
						end
					end
				end
				if item.requirements and item.requirements.level and item.requirements.level > stage.level then
					push(res.errors, string.format("gear in %s: '%s' needs level %d, stage is level %d",
						gear.slot, entry.name, item.requirements.level, stage.level))
				end
			end
		end
		if itemsTab.activeItemSet[gear.slot] and (gear.note or gear.advice) then
			itemsTab.activeItemSet[gear.slot].note = gear.note or gear.advice
		end
		local map = data.buildFileInventorySlotMap[gear.slot]
		if map then entry.inventory_id, entry.slot_x = map.id, map.slot_x end
	end
	itemsTab:PopulateSlots()
	frame()


	-- Skills
	-- "mode" picks which of a skill's stat sets Path of Building calculates: the label
	-- the skill's own dropdown shows ("Enraged"), or its position in that list.
	local function setMode(gem, mode, what)
		local effect = gem and gem.gemData and gem.gemData.grantedEffect
		local index
		for i, set in ipairs(effect and effect.statSets or {}) do
			if i == mode or (set.label and set.label:lower() == tostring(mode):lower()) then index = i end
		end
		if not index then
			local labels = {}
			for _, set in ipairs(effect and effect.statSets or {}) do push(labels, tostring(set.label)) end
			push(res.errors, string.format("skill '%s': mode '%s' is not one of: %s", tostring(what), tostring(mode), table.concat(labels, ", ")))
			return
		end
		gem.statSet = gem.statSet or {}
		gem.statSet[effect.id] = index
		gem.statSetCalcs = gem.statSetCalcs or {}
		gem.statSetCalcs[effect.id] = index
	end
	local skillsTab = build.skillsTab
	local mainGroupIndex
	local grantedRequests = {}
	for _, skill in ipairs(stage.skills or {}) do
		if skill.granted then
			push(grantedRequests, skill)
		else
			local lines = {}
			if skill.label then push(lines, "Label: " .. skill.label) end
			push(lines, gemLine(skill.gem, skill.level, skill.quality))
			for _, support in ipairs(skill.supports or {}) do
				support = supportEntry(support)
				push(lines, gemLine(support.gem, support.level or 1, support.quality))
			end
			local before = #skillsTab.socketGroupList
			skillsTab:PasteSocketGroup(table.concat(lines, "\n"))
			local group = skillsTab.socketGroupList[#skillsTab.socketGroupList]
			if #skillsTab.socketGroupList == before or not group then
				push(res.errors, "skill '" .. tostring(skill.gem) .. "' could not be added (check the name)")
			else
				skillsTab:ProcessSocketGroup(group)
				if #group.gemList ~= 1 + #(skill.supports or {}) then
					push(res.errors, string.format("skill '%s': %d of %d gems were recognised (a name has unsupported characters)",
						skill.gem, #group.gemList, 1 + #(skill.supports or {})))
				end
				group.enabled = skill.enabled ~= false
				group.includeInFullDPS = skill.full_dps or false
				if skill.count then group.gemList[1].count = skill.count end
				if skill.mode then setMode(group.gemList[1], skill.mode, skill.gem) end
				if skill.main then mainGroupIndex = #skillsTab.socketGroupList end
			end
		end
	end
	frame()
	-- Skills granted by the tree or by items: attach supports to the generated group.
	for _, skill in ipairs(grantedRequests) do
		local found
		for index, group in ipairs(skillsTab.socketGroupList) do
			local first = group.gemList[1]
			if (group.source or group.sourceNode or group.sourceItem) and first and first.nameSpec
				and first.nameSpec:lower() == skill.granted:lower() then
				found = group
				if skill.level then first.level = skill.level end
				for _, support in ipairs(skill.supports or {}) do
					support = supportEntry(support)
					push(group.gemList, {
						nameSpec = support.gem, level = support.level or 1, quality = support.quality or 0,
						enabled = true, count = 1, enableGlobal1 = true, enableGlobal2 = true,
					})
				end
				skillsTab:ProcessSocketGroup(group)
				if skill.mode then setMode(first, skill.mode, skill.granted) end
				group.includeInFullDPS = skill.full_dps or false
				if skill.main then mainGroupIndex = index end
				break
			end
		end
		if not found then
			local names = {}
			for _, group in ipairs(skillsTab.socketGroupList) do
				if group.source or group.sourceNode or group.sourceItem then
					push(names, tostring(group.gemList[1] and group.gemList[1].nameSpec))
				end
			end
			push(res.errors, string.format("granted skill '%s' is not present at this stage (granted skills here: %s)",
				skill.granted, #names > 0 and table.concat(names, ", ") or "none"))
		end
	end
	if mainGroupIndex then build.mainSocketGroup = mainGroupIndex end

	-- Config
	local input = build.configTab.input
	input.resistancePenalty = lib.resistancePenaltyForLevel(stage.level)
	for _, source in ipairs({ def.config or {}, stage.config or {} }) do
		for key, value in pairs(source) do input[key] = value end
	end
	build.configTab:BuildModList()
	frame()

	-- Attribute choices for travel nodes first taken in this stage: cover unmet
	-- requirements first (largest shortfall first), the rest go to the default.
	if #newAttributeNodes > 0 then
		local output = build.calcsTab.mainOutput
		local have = { Strength = output.Str or 0, Dexterity = output.Dex or 0, Intelligence = output.Int or 0 }
		local need = { Strength = output.ReqStr or 0, Dexterity = output.ReqDex or 0, Intelligence = output.ReqInt or 0 }
		local defaultName = ({ str = "Strength", dex = "Dexterity", int = "Intelligence" })[(def.default_attribute or "Strength"):lower()]
			or def.default_attribute or "Strength"
		for _, nodeId in ipairs(newAttributeNodes) do
			if not attributeChoices[nodeId] then
				local pick, worst = defaultName, 0
				-- A fixed order, so that equal shortfalls are broken the same way every time.
				for _, name in ipairs({ "Strength", "Dexterity", "Intelligence" }) do
					local shortfall = need[name] - have[name]
					if shortfall > worst then pick, worst = name, shortfall end
				end
				if pick ~= defaultName then
					have[defaultName] = have[defaultName] - 5
					have[pick] = have[pick] + 5
				end
				if record then attributeChoices[nodeId] = pick end
				lib.setAttribute(spec, spec.nodes[nodeId], pick)
			end
		end
		spec:BuildAllDependsAndPaths()
		frame()
	end
	frame()

	-- Collect results
	local output = build.calcsTab.mainOutput or {}
	local used, ascUsed = lib.countPoints(spec)
	res.points = {
		-- Some ascendancy passives grant passive points (Pathfinder's Path Seeker): Path of
		-- Building adds them up as ExtraPoints.
		used = used, available = stage.passive_points or (lib.pointsAtLevel(stage.level) + (output.ExtraPoints or 0)),
		ascendancy_used = ascUsed, ascendancy_available = stage.ascendancy_points or lib.ascendancyPointsAtLevel(stage.level),
	}
	if res.points.used > res.points.available then
		push(res.errors, string.format("uses %d passive points but only %d are available at level %d",
			res.points.used, res.points.available, stage.level))
	end
	if res.points.ascendancy_used > res.points.ascendancy_available then
		push(res.errors, string.format("uses %d ascendancy points but only %d are available at level %d",
			res.points.ascendancy_used, res.points.ascendancy_available, stage.level))
	end

	local function choiceParent(node)
		if not node.isMultipleChoiceOption then return nil end
		for _, other in ipairs(node.linked or {}) do
			if other.isMultipleChoice and other.alloc then return other.dn end
		end
		return nil
	end
	res.nodes = {}
	for id, node in pairs(spec.allocNodes) do
		if node.type ~= "ClassStart" and node.type ~= "AscendClassStart" then
			push(res.nodes, {
				id = id, string_id = node.stringId, name = node.dn, type = node.type,
				stats = lib.nodeStats(node), ascendancy = node.ascendancyName,
				attribute = node.isAttribute or nil,
				-- free: a quest reward, which is not a point on the tree. An ascendancy passive that
				-- costs no point (Smith's Masterwork) is still on the tree: others connect through it.
				free = (node.isFreeAllocate and not node.ascendancyName) or nil,
				no_cost = (node.isFreeAllocate and node.ascendancyName and true) or nil,
				-- choice_of: this passive is the option picked on a passive that offers several
				-- (Path of the Sorceress on Path Seeker). It costs no point of its own.
				choice_of = choiceParent(node),
				stage = allocationStage[id],
			})
		end
	end
	table.sort(res.nodes, function(a, b) return a.id < b.id end)

	res.skills = {}
	local supportColours = {}
	for index, group in ipairs(skillsTab.socketGroupList) do
		local gems = {}
		local supportCount = 0
		for _, gemInstance in ipairs(group.gemList) do
			local gem = describeGem(gemInstance)
			push(gems, gem)
			if gem.error then push(res.errors, "skill gem: " .. gem.error) end
			local generated = gem.from_tree or gem.from_item or group.source or group.sourceNode or group.sourceItem
			if gem.req_level and gem.req_level > stage.level and not generated then
				push(res.errors, string.format("gem '%s' level %d needs character level %d, stage is level %d",
					tostring(gem.name), gem.level or 0, gem.req_level, stage.level))
			end
			if gem.support then
				supportCount = supportCount + 1
				local minLevel = SUPPORT_TIER_LEVEL[gem.tier or 1]
				if minLevel and minLevel > stage.level then
					push(res.errors, string.format("support '%s' is tier %d, which drops from level %d; stage is level %d",
						tostring(gem.name), gem.tier, minLevel, stage.level))
				end
				if gem.colour then supportColours[gem.colour] = (supportColours[gem.colour] or 0) + 1 end
			elseif gem.tier and gem.tier > 0 and (gem.level or 0) < gem.tier and not generated then
				push(res.errors, string.format("gem '%s' is tier %d and cannot be below gem level %d (given level %d)",
					tostring(gem.name), gem.tier, gem.tier, gem.level or 0))
			end
		end
		local generatedGroup = group.source or group.sourceNode or group.sourceItem
		local socketLimit
		if generatedGroup then
			socketLimit = stage.level >= 90 and 5 or stage.level >= 64 and 4 or stage.level >= 36 and 3 or 2
		else
			socketLimit = stage.level >= 80 and 5 or stage.level >= 52 and 4 or stage.level >= 30 and 3 or 2
		end
		local isMeta = gems[1] and gems[1].gem_type == "Buff" and false
		if supportCount > socketLimit and not isMeta then
			push(res.warnings, string.format("'%s' has %d supports; expect about %d support sockets at level %d",
				tostring(gems[1] and gems[1].name), supportCount, socketLimit, stage.level))
		end
		push(res.skills, {
			label = group.label ~= "" and group.label or nil,
			enabled = group.enabled ~= false, main = index == build.mainSocketGroup,
			source = group.source or (group.sourceNode and "Tree") or (group.sourceItem and "Item") or nil,
			gems = gems,
		})
	end

	local keys = {
		"Life", "LifeUnreserved", "LifeRegenRecovery", "EnergyShield", "Mana", "ManaUnreserved", "ManaRegenRecovery",
		"Spirit", "SpiritUnreserved", "Str", "Dex", "Int", "ReqStr", "ReqDex", "ReqInt",
		"FireResist", "ColdResist", "LightningResist", "ChaosResist",
		"FireResistOverCap", "ColdResistOverCap", "LightningResistOverCap",
		"Armour", "Evasion", "Ward", "DeflectionRating", "DeflectChance", "EffectiveBlockChance", "BlockChance", "PhysicalDamageReduction",
		"EvadeChance", "TotalEHP", "PhysicalMaximumHitTaken", "FireMaximumHitTaken", "ColdMaximumHitTaken",
		"LightningMaximumHitTaken", "ChaosMaximumHitTaken", "EffectiveMovementSpeedMod",
		"TotalDPS", "TotalDot", "CombinedDPS", "FullDPS", "AverageDamage", "Speed", "HitChance", "CritChance",
		"IgniteDPS", "BleedDPS", "PoisonDPS", "CullMultiplier", "ManaCost", "SpiritCost", "ActiveMinionLimit", "ActiveTotemLimit", "TotemPlacementTime",
	}
	res.stats = {}
	for _, key in ipairs(keys) do
		local value = output[key]
		if type(value) == "number" and value == value and value ~= math.huge and value ~= -math.huge then
			res.stats[key] = math.floor(value * 100 + 0.5) / 100
		end
	end
	if output.Minion then
		res.minion = {}
		for _, key in ipairs({ "Life", "EnergyShield", "TotalDPS", "TotalDot", "CombinedDPS", "AverageDamage", "Speed",
			"FireResist", "ColdResist", "LightningResist", "ChaosResist", "Armour", "IgniteDPS", "PoisonDPS", "BleedDPS", "CullMultiplier" }) do
			local value = output.Minion[key]
			if type(value) == "number" and value == value and value ~= math.huge then
				res.minion[key] = math.floor(value * 100 + 0.5) / 100
			end
		end
	end
	local mainSkill = build.calcsTab.mainEnv and build.calcsTab.mainEnv.player and build.calcsTab.mainEnv.player.mainSkill
	if mainSkill and mainSkill.activeEffect and mainSkill.activeEffect.grantedEffect then
		res.main_skill = mainSkill.activeEffect.grantedEffect.name
		-- Every tamed beast shares one granted effect, whose name is that of whichever
		-- beast Path of Building set up last. The gem itself knows which beast it holds.
		local gem = mainSkill.activeEffect.srcInstance
		if gem and type(gem.nameSpec) == "string" and gem.nameSpec:match("^Companion: ") then
			res.main_skill = gem.nameSpec
		end
		local set = mainSkill.activeEffect.statSet
		local label = set and set.index and set.index > 1 and mainSkill.activeEffect.grantedEffect.statSets[set.index]
			and mainSkill.activeEffect.grantedEffect.statSets[set.index].label
		if label then res.main_mode = label end
		-- Every mode of a skill that has several; without main_mode, the first is calculated.
		local sets = mainSkill.activeEffect.grantedEffect.statSets or {}
		if #sets > 1 then
			res.main_modes = {}
			for _, each in ipairs(sets) do push(res.main_modes, tostring(each.label)) end
		end
		-- Path of Building shows some skills as average damage: their CombinedDPS is one use,
		-- not a rate (see tools/check_targets.py). The flag is 1 or true where it is set.
		res.stats.showAverage = mainSkill.skillData.showAverage and true or false
		local minionSkill = mainSkill.minion and mainSkill.minion.mainSkill
		if res.minion and minionSkill then
			res.minion.showAverage = minionSkill.skillData.showAverage and true or false
		end
	end

	local stats = res.stats
	for _, attr in ipairs({ { "Str", "ReqStr", "Strength" }, { "Dex", "ReqDex", "Dexterity" }, { "Int", "ReqInt", "Intelligence" } }) do
		if (stats[attr[2]] or 0) > (stats[attr[1]] or 0) then
			push(res.errors, string.format("%s %d is below the %d required by gems and gear", attr[3], stats[attr[1]] or 0, stats[attr[2]]))
		end
	end
	for colour, key in pairs({ Strength = "Str", Dexterity = "Dex", Intelligence = "Int" }) do
		local count = supportColours[colour] or 0
		if count * 5 > (stats[key] or 0) then
			push(res.errors, string.format("%d %s supports need %d %s, character has %d", count, colour, count * 5, colour, stats[key] or 0))
		end
	end
	res.support_colours = supportColours
	-- Spirit a skill reserves that Path of Building does not count (more Skeletal Warriors
	-- from a sceptre than the two it gives for nothing): the spec states it per skill.
	local unseen = 0
	for _, skill in ipairs(stage.skills or {}) do
		if skill.enabled ~= false and tonumber(skill.spirit) then unseen = unseen + tonumber(skill.spirit) end
	end
	if unseen > 0 and stats.SpiritUnreserved then
		stats.SpiritUnreserved = stats.SpiritUnreserved - unseen
		res.spirit_unseen = unseen
	end
	if (stats.SpiritUnreserved or 0) < 0 then
		push(res.errors, string.format("Spirit is over-reserved by %d (total %d)", -stats.SpiritUnreserved, stats.Spirit or 0))
	end
	if (stats.ManaUnreserved or 0) < 0 then push(res.errors, "Mana is over-reserved") end
	local cap = 75
	for _, element in ipairs({ "Fire", "Cold", "Lightning" }) do
		local value = stats[element .. "Resist"]
		if value and value < cap and stage.level >= 30 then
			push(res.warnings, string.format("%s resistance is %d%% (cap %d%%) with the act penalty for level %d", element, value, cap, stage.level))
		end
	end
	for _, entry in ipairs(res.items) do
		for _, line in ipairs(entry.unsupported or {}) do
			push(res.warnings, string.format("Path of Building does not model this line on %s: %s", entry.slot, line))
		end
	end
	-- Last: it recalculates the build. The combined file's pass (record false) discards results.
	if record then res.opening = measureOpening(stage) end
	return res
end

local function prepareFreshBuild()
	newBuild()
	build.buildName = def.name or slug
end

local result = {
	slug = slug, name = def.name, class = def.class, ascendancy = def.ascendancy,
	pob_version = launch and launch.versionNumber or nil,
	tree_version = nil, stages = {}, ok = true,
}

if type(def.stages) ~= "table" or #def.stages == 0 then
	error("spec has no stages")
end

-- Pass 1: one standalone build per stage, at that stage's level.
for index, stage in ipairs(def.stages) do
	prepareFreshBuild()
	local ok, res = xpcall(function() return applyStage(index, true) end, debug.traceback)
	if not ok then
		res = { id = stage.id, label = stage.label, level = stage.level, errors = { "internal error: " .. tostring(res) }, warnings = {} }
	end
	result.tree_version = build.spec and build.spec.treeVersion
	local newNodes = {}
	for _, id in ipairs(allocationOrder) do
		if allocationStage[id] == index then newNodes[#newNodes + 1] = id end
	end
	res.new_nodes = newNodes
	if #res.errors > 0 then result.ok = false end
	local xml = build:SaveDB(slug)
	if xml then
		res.xml_file = slug .. "." .. stage.id .. ".xml"
		lib.writeFile(outDir .. "/" .. res.xml_file, xml)
	else
		push(res.errors, "Path of Building could not save this stage")
		result.ok = false
	end
	result.stages[index] = res
end
result.allocation_order = allocationOrder
result.attribute_choices = {}
for id, name in pairs(attributeChoices) do result.attribute_choices[tostring(id)] = name end

-- Pass 2: one build holding every stage as a loadout.
prepareFreshBuild()
local okAll, errAll = xpcall(function()
	for index, stage in ipairs(def.stages) do
		local title = string.format("L%d %s", stage.level, stage.label or stage.id)
		if index == 1 then
			build.treeTab.specList[1].title = title
			build.itemsTab.itemSets[build.itemsTab.activeItemSetId].title = title
			build.skillsTab.skillSets[build.skillsTab.activeSkillSetId].title = title
			local configSet = build.configTab.configSets and build.configTab.configSets[build.configTab.activeConfigSetId]
			if configSet then configSet.title = title end
			build:SyncLoadouts()
		else
			build:NewLoadout(title)
		end
		applyStage(index, false)
	end
end, debug.traceback)
if okAll then
	local xml = build:SaveDB(slug)
	if xml then
		result.xml_file = slug .. ".xml"
		lib.writeFile(outDir .. "/" .. result.xml_file, xml)
	end
else
	result.combined_error = tostring(errAll)
end

lib.writeJSON(outDir .. "/" .. slug .. ".json", result)

-- Human-readable summary on stdout
print("")
print(string.format("== %s (%s / %s), tree %s ==", tostring(def.name), tostring(def.class), tostring(def.ascendancy), tostring(result.tree_version)))
for _, res in ipairs(result.stages) do
	local s = res.stats or {}
	local p = res.points or {}
	print(string.format("-- %s (level %d): passives %s/%s, ascendancy %s/%s, main skill: %s",
		tostring(res.label or res.id), res.level, tostring(p.used), tostring(p.available),
		tostring(p.ascendancy_used), tostring(p.ascendancy_available), tostring(res.main_skill)))
	print(string.format("   Life %s  ES %s  Mana %s  Spirit %s (free %s)  Str/Dex/Int %s/%s/%s (need %s/%s/%s)",
		tostring(s.Life), tostring(s.EnergyShield), tostring(s.Mana), tostring(s.Spirit), tostring(s.SpiritUnreserved),
		tostring(s.Str), tostring(s.Dex), tostring(s.Int), tostring(s.ReqStr), tostring(s.ReqDex), tostring(s.ReqInt)))
	print(string.format("   Res F/C/L/Chaos %s/%s/%s/%s  Armour %s  Evasion %s  Block %s  EHP %s  DPS %s (dot %s, combined %s)",
		tostring(s.FireResist), tostring(s.ColdResist), tostring(s.LightningResist), tostring(s.ChaosResist),
		tostring(s.Armour), tostring(s.Evasion), tostring(s.EffectiveBlockChance), tostring(s.TotalEHP),
		tostring(s.TotalDPS), tostring(s.TotalDot), tostring(s.CombinedDPS)))
	if res.minion then
		print(string.format("   Minion: Life %s  DPS %s (combined %s)", tostring(res.minion.Life), tostring(res.minion.TotalDPS), tostring(res.minion.CombinedDPS)))
	end
	for _, message in ipairs(res.errors or {}) do print("   ERROR: " .. message) end
	for _, message in ipairs(res.warnings or {}) do print("   warning: " .. message) end
end
if result.combined_error then print("ERROR building the combined loadout file: " .. result.combined_error) end
print(result.ok and "RESULT: OK" or "RESULT: ERRORS")
