-- Look things up in Path of Building's 1.0 data while authoring a build spec.
-- Usage: tools/pob/run.sh <abs>/tools/pob/query.lua <Class> <Ascendancy|-> <command> [args] [--spec <abs spec.json> --stage <id>]
-- Commands:
--   search <text> [more text...]  passives whose name or stats contain every given text (main tree, quest rewards, this ascendancy)
--   near <points> [Notable|Keystone|Socket]  passives of that kind within N points of the current tree
--   path <node>                   the nodes Path of Building would allocate to reach a passive
--   ascendancy                    every passive of the ascendancy
--   quest                         campaign reward nodes (free to allocate)
--   gems <text>                   skill, spirit and support gems whose name or tags contain the text
--   gem <exact name>              one gem: tags, attribute needs, level requirement and Spirit cost by gem level
--   bases <text>                  item base types by name or item class
--   unique <text>                 unique items by name, with their full text
--   slots                         gear slot names accepted in a spec
-- With --spec/--stage, distances and paths start from that stage's allocated tree instead of the class start.
local lib = require "lib"

local args = { ... }
local opts, positional = {}, {}
do
	local i = 1
	while i <= #args do
		if args[i] == "--spec" or args[i] == "--stage" then
			opts[args[i]:sub(3)] = args[i + 1]
			i = i + 2
		else
			positional[#positional + 1] = args[i]
			i = i + 1
		end
	end
end
local className, ascendArg, command = positional[1], positional[2], positional[3]
if not command then error("usage: query.lua <Class> <Ascendancy|-> <command> [args]") end

newBuild()
local spec = build.spec
local classId, ascendId = lib.findClass(spec.tree, className, ascendArg ~= "-" and ascendArg or nil)
if not classId then error("unknown class " .. tostring(className)) end
spec:SelectClass(classId)
local ascendName
if ascendId then
	spec:SelectAscendClass(ascendId)
	ascendName = spec.tree.classes[classId].classes[ascendId].name
elseif ascendArg and ascendArg ~= "-" then
	error("unknown ascendancy " .. ascendArg .. " for " .. className)
end
spec:BuildAllDependsAndPaths()

if opts.spec then
	local def = lib.readJSON(opts.spec)
	for _, stage in ipairs(def.stages or {}) do
		for _, listName in ipairs({ "passives", "ascendancy", "quest" }) do
			for _, ref in ipairs(stage[listName] or {}) do
				local nodeRef = type(ref) == "table" and ref.node or ref
				local node = lib.resolveNode(spec, nodeRef, listName == "ascendancy" and ascendName or nil)
				if node then lib.allocate(spec, node) end
			end
		end
		if opts.stage and stage.id == opts.stage then break end
	end
	spec:BuildAllDependsAndPaths()
	local used, ascUsed = lib.countPoints(spec)
	print(string.format("(starting from spec tree: %d passive points, %d ascendancy points allocated)", used, ascUsed))
end

local function visible(node)
	if type(node.id) ~= "number" or not node.dn then return false end
	if node.type == "ClassStart" or node.type == "AscendClassStart" or node.type == "OnlyImage" then return false end
	if node.ascendancyName and node.ascendancyName ~= ascendName then return false end
	return true
end

local function printNode(node)
	local where = node.ascendancyName and ("[" .. node.ascendancyName .. "] ") or (node.isFreeAllocate and "[quest] " or "")
	local extra = ""
	local treeNode = spec.tree.nodes[node.id]
	if treeNode and treeNode.isMultipleChoiceVariant and treeNode.options then
		local names = {}
		for _, option in ipairs(treeNode.options) do names[#names + 1] = tostring(option.dn) end
		extra = "  {choices: " .. table.concat(names, " | ") .. "}"
	end
	print(string.format("#%-6d %-9s %s%s%s  (%s points away)  %s%s", node.id, node.type, where, node.dn,
		node.alloc and " [allocated]" or "", tostring(node.pathDist), table.concat(lib.nodeStats(node), " / "), extra))
end

local function sortedNodes(filter)
	local list = {}
	for _, node in pairs(spec.nodes) do
		if visible(node) and filter(node) then list[#list + 1] = node end
	end
	table.sort(list, function(a, b)
		local da, db = tonumber(a.pathDist) or 9999, tonumber(b.pathDist) or 9999
		if da ~= db then return da < db end
		return a.id < b.id
	end)
	return list
end

if command == "search" then
	local needles = {}
	for i = 4, #positional do needles[#needles + 1] = positional[i]:lower() end
	local list = sortedNodes(function(node)
		local hay = (node.dn .. " " .. table.concat(lib.nodeStats(node), " ")):lower()
		for _, needle in ipairs(needles) do
			if not hay:find(needle, 1, true) then return false end
		end
		return true
	end)
	for i = 1, math.min(#list, 60) do printNode(list[i]) end
	print(string.format("%d passives match%s", #list, #list > 60 and " (showing the nearest 60)" or ""))
elseif command == "near" then
	local limit = tonumber(positional[4]) or 10
	local kind = positional[5]
	local list = sortedNodes(function(node)
		if node.alloc or node.ascendancyName or node.isFreeAllocate then return false end
		if (tonumber(node.pathDist) or 9999) > limit then return false end
		if kind then return node.type == kind end
		return node.type == "Notable" or node.type == "Keystone" or node.type == "Socket"
	end)
	for _, node in ipairs(list) do printNode(node) end
	print(#list .. " passives")
elseif command == "path" then
	local node, err = lib.resolveNode(spec, positional[4], nil)
	if not node and ascendName then node = lib.resolveNode(spec, positional[4], ascendName) end
	if not node then error(err) end
	if not node.path then error("that passive cannot be reached") end
	print(string.format("Path to %s (#%d): %d points", node.dn, node.id, #node.path))
	for i = #node.path, 1, -1 do printNode(node.path[i]) end
elseif command == "ascendancy" then
	local list = sortedNodes(function(node) return node.ascendancyName == ascendName and ascendName ~= nil end)
	for _, node in ipairs(list) do printNode(node) end
elseif command == "quest" then
	local list = sortedNodes(function(node) return node.isFreeAllocate and not node.ascendancyName end)
	for _, node in ipairs(list) do printNode(node) end
elseif command == "gems" then
	local needle = (positional[4] or ""):lower()
	local list = {}
	for _, gem in pairs(data.gems) do
		local hay = (gem.name .. " " .. (gem.tagString or "") .. " " .. (gem.gemType or "")):lower()
		if hay:find(needle, 1, true) then list[#list + 1] = gem end
	end
	table.sort(list, function(a, b) return a.name < b.name end)
	for _, gem in ipairs(list) do
		local effect = gem.grantedEffect
		print(string.format("%-34s %-8s tier %-2s  str/dex/int %s/%s/%s  [%s]%s", gem.name, tostring(gem.gemType), tostring(gem.Tier),
			tostring(gem.reqStr), tostring(gem.reqDex), tostring(gem.reqInt), tostring(gem.tagString),
			effect and effect.hideFromSideBar and " (not an active skill)" or ""))
	end
	print(#list .. " gems")
elseif command == "gem" then
	local wanted = table.concat(positional, " ", 4):lower()
	local found = false
	for _, gem in pairs(data.gems) do
		if gem.name:lower() == wanted then
			found = true
			local effect = gem.grantedEffect
			print(string.format("%s  (%s, tier %s)  tags: %s", gem.name, tostring(gem.gemType), tostring(gem.Tier), tostring(gem.tagString)))
			print("  game id: " .. tostring(gem.gameId))
			print("  attribute weighting str/dex/int: " .. gem.reqStr .. "/" .. gem.reqDex .. "/" .. gem.reqInt)
			print("  " .. tostring(effect.description))
			if effect.weaponTypes then
				local weapons = {}
				for weapon in pairs(effect.weaponTypes) do weapons[#weapons + 1] = weapon end
				table.sort(weapons)
				print("  usable with: " .. table.concat(weapons, ", "))
			end
			local maxLevel = effect.support and 1 or 20
			for level = 1, maxLevel do
				local row = effect.levels and effect.levels[level]
				if row and (level == 1 or level % 2 == 0 or effect.support) then
					local req = row.levelRequirement or 0
					local parts = { string.format("  gem level %-2d needs character level %-2d", level, req) }
					parts[#parts + 1] = string.format("attributes %d/%d/%d",
						calcLib.getGemStatRequirement(req, gem.reqStr, effect.support),
						calcLib.getGemStatRequirement(req, gem.reqDex, effect.support),
						calcLib.getGemStatRequirement(req, gem.reqInt, effect.support))
					if row.spiritReservationFlat then parts[#parts + 1] = "Spirit " .. row.spiritReservationFlat end
					if row.spiritReservationPercent then parts[#parts + 1] = "Spirit " .. row.spiritReservationPercent .. "%" end
					if row.cost then
						for resource, amount in pairs(row.cost) do parts[#parts + 1] = resource .. " cost " .. tostring(amount) end
					end
					print(table.concat(parts, ", "))
				end
			end
		end
	end
	if not found then print("no gem named '" .. wanted .. "' (try: gems <text>)") end
elseif command == "bases" then
	local needle = (positional[4] or ""):lower()
	local list = {}
	for name, base in pairs(data.itemBases) do
		if (name .. " " .. tostring(base.type) .. " " .. tostring(base.subType or "")):lower():find(needle, 1, true) then
			list[#list + 1] = { name = name, base = base }
		end
	end
	table.sort(list, function(a, b)
		local la, lb = a.base.req and a.base.req.level or 0, b.base.req and b.base.req.level or 0
		if la ~= lb then return la < lb end
		return a.name < b.name
	end)
	for _, entry in ipairs(list) do
		local base = entry.base
		local req = base.req or {}
		local detail = {}
		for _, group in ipairs({ base.weapon, base.armour }) do
			for key, value in pairs(group or {}) do
				if type(value) ~= "table" then detail[#detail + 1] = key .. "=" .. tostring(value) end
			end
		end
		table.sort(detail)
		print(string.format("%-28s %-16s level %-2s str/dex/int %s/%s/%s%s%s  %s", entry.name,
			tostring(base.type) .. (base.subType and ("/" .. base.subType) or ""), tostring(req.level or 1),
			tostring(req.str or 0), tostring(req.dex or 0), tostring(req.int or 0),
			base.spirit and ("  Spirit " .. base.spirit) or "",
			base.implicit and ("  implicit: " .. base.implicit:gsub("\n", " / ")) or "", table.concat(detail, " ")))
	end
	print(#list .. " bases")
elseif command == "unique" then
	local needle = (positional[4] or ""):lower()
	local count = 0
	for name, item in pairs(main.uniqueDB and main.uniqueDB.list or {}) do
		if name:lower():find(needle, 1, true) then
			count = count + 1
			print("=== " .. name)
			print(item.raw or item:BuildRaw())
		end
	end
	print(count .. " uniques")
elseif command == "slots" then
	local names = {}
	for name in pairs(build.itemsTab.slots) do
		if not name:find("Jewel Socket") and not name:find("^Jewel %d") and not name:find("Set 3") then names[#names + 1] = name end
	end
	table.sort(names)
	print(table.concat(names, "\n"))
	print("Passive tree jewel sockets are named 'Jewel <socket node id>'.")
else
	error("unknown command " .. command)
end
