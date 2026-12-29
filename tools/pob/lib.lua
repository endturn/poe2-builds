-- Shared helpers for driving headless Path of Building from a build spec.
-- Loaded with require("lib") from the action scripts in this folder.
local dkjson = require "dkjson"

local M = {}

-- Levels at which the 12 campaign rewards of 2 passive points each are picked up
-- (two per act, at roughly the area level of the quest).
M.QUEST_POINT_LEVELS = { 8, 13, 22, 29, 36, 43, 48, 52, 56, 59, 62, 64 }
-- Levels at which each set of 2 ascendancy points is realistically earned.
M.ASCENDANCY_LEVELS = { 22, 38, 65, 75 }

function M.readFile(path)
	local f, err = io.open(path, "r")
	if not f then error("cannot read " .. path .. ": " .. tostring(err)) end
	local text = f:read("*a")
	f:close()
	return text
end

function M.writeFile(path, text)
	local f, err = io.open(path, "w")
	if not f then error("cannot write " .. path .. ": " .. tostring(err)) end
	f:write(text)
	f:close()
end

function M.readJSON(path)
	local value, _, err = dkjson.decode(M.readFile(path))
	if value == nil then error("invalid JSON in " .. path .. ": " .. tostring(err)) end
	return value
end

function M.writeJSON(path, value)
	M.writeFile(path, dkjson.encode(value, { indent = true }))
end

function M.pointsAtLevel(level)
	local points = level - 1
	for _, questLevel in ipairs(M.QUEST_POINT_LEVELS) do
		if level >= questLevel then points = points + 2 end
	end
	return points
end

function M.ascendancyPointsAtLevel(level)
	local points = 0
	for _, ascLevel in ipairs(M.ASCENDANCY_LEVELS) do
		if level >= ascLevel then points = points + 2 end
	end
	return points
end

-- Level at which the Nth passive point (1-based) becomes available.
function M.levelForPoint(n)
	for level = 1, 100 do
		if M.pointsAtLevel(level) >= n then return level end
	end
	return 100
end

function M.resistancePenaltyForLevel(level)
	if level < 16 then return 0
	elseif level < 33 then return -10
	elseif level < 46 then return -20
	elseif level < 54 then return -30
	elseif level < 61 then return -40
	elseif level < 65 then return -50
	end
	return -60
end

local function stripColour(text)
	return (tostring(text or ""):gsub("%^x%x%x%x%x%x%x", ""):gsub("%^%d", ""))
end
M.stripColour = stripColour

function M.nodeStats(node)
	local out = {}
	for _, line in ipairs(node.sd or {}) do out[#out + 1] = stripColour(line) end
	return out
end

function M.findClass(tree, className, ascendName)
	local classId, ascendId
	for id, class in pairs(tree.classes) do
		if class.name:lower() == className:lower() then
			classId = id
			if ascendName and ascendName ~= "" then
				for aid, asc in pairs(class.classes or {}) do
					if asc.name:lower() == ascendName:lower() then ascendId = aid end
				end
			end
		end
	end
	return classId, ascendId
end

-- Resolve a passive reference: a node id (number, or "#123"), or a node name.
-- Names are matched case-insensitively. Within an ascendancy list only that
-- ascendancy's nodes match; otherwise only main-tree and quest nodes match.
-- Returns node, or nil plus an error message listing the candidates.
function M.resolveNode(spec, ref, ascendName)
	if type(ref) == "number" then
		local node = spec.nodes[ref]
		if not node then return nil, "no node with id " .. ref end
		return node
	end
	ref = tostring(ref)
	local idText = ref:match("^#(%d+)$") or ref:match("^(%d+)$")
	if idText then
		local node = spec.nodes[tonumber(idText)]
		if not node then return nil, "no node with id " .. idText end
		return node
	end
	local wanted = ref:lower()
	local matches = {}
	for _, node in pairs(spec.nodes) do
		if type(node.id) == "number" and node.dn and node.dn:lower() == wanted
			and node.type ~= "ClassStart" and node.type ~= "AscendClassStart" and node.type ~= "OnlyImage" then
			if ascendName then
				if node.ascendancyName == ascendName then matches[#matches + 1] = node end
			elseif not node.ascendancyName then
				matches[#matches + 1] = node
			end
		end
	end
	if #matches == 1 then return matches[1] end
	if #matches == 0 then
		return nil, "no passive named '" .. ref .. "'" .. (ascendName and (" in " .. ascendName) or "")
	end
	table.sort(matches, function(a, b) return a.id < b.id end)
	local parts = {}
	for i = 1, math.min(#matches, 12) do
		local node = matches[i]
		parts[#parts + 1] = string.format("#%d (%s; %s; %s points away)", node.id, node.type,
			table.concat(M.nodeStats(node), " / "), tostring(node.pathDist))
	end
	return nil, string.format("'%s' matches %d passives, use an id: %s", ref, #matches, table.concat(parts, "; "))
end

local function attributeIndex(node, attrName)
	local wanted = ({ str = "Strength", dex = "Dexterity", int = "Intelligence" })[attrName:lower()] or attrName
	for index, option in ipairs(node.options or {}) do
		if option.dn == wanted then return index, wanted end
	end
end

-- Allocate one target on the active spec, pathing to it by the shortest route.
-- Returns the list of newly allocated nodes, ordered from the existing tree outwards.
function M.allocate(spec, node)
	local before = {}
	for id in pairs(spec.allocNodes) do before[id] = true end
	if node.alloc then return {} end
	if not node.path then return nil, "cannot be reached from the allocated tree" end
	local path = {}
	for _, pathNode in ipairs(node.path) do path[#path + 1] = pathNode end
	spec:AllocNode(node)
	local added = {}
	for i = #path, 1, -1 do
		local pathNode = path[i]
		if not before[pathNode.id] and spec.allocNodes[pathNode.id] then
			added[#added + 1] = spec.allocNodes[pathNode.id]
			before[pathNode.id] = true
		end
	end
	-- Anything else that became allocated (should not happen, but never lose a node)
	for id, allocNode in pairs(spec.allocNodes) do
		if not before[id] then added[#added + 1] = allocNode end
	end
	if not spec.allocNodes[node.id] then return nil, "allocation was refused by Path of Building" end
	return added
end

function M.setAttribute(spec, node, attrName)
	local index, fullName = attributeIndex(spec.tree.nodes[node.id], attrName)
	if not index then return false end
	spec:SwitchAttributeNode(node.id, index)
	if spec.hashOverrides[node.id] then
		spec:ReplaceNode(spec.nodes[node.id], spec.hashOverrides[node.id])
	end
	return true, fullName
end

function M.setChoice(spec, node, choiceName)
	local treeNode = spec.tree.nodes[node.id]
	for _, option in ipairs(treeNode.options or {}) do
		if option.dn and option.dn:lower() == choiceName:lower() then
			return spec:SwitchVariantNode(node.id, option.effectId)
		end
	end
	local names = {}
	for _, option in ipairs(treeNode.options or {}) do names[#names + 1] = tostring(option.dn) end
	return false, "choices are: " .. table.concat(names, ", ")
end

function M.countPoints(spec)
	local used, ascUsed = 0, 0
	for _, node in pairs(spec.allocNodes) do
		if node.type ~= "ClassStart" and node.type ~= "AscendClassStart" and node.isFreeAllocate == nil then
			if node.ascendancyName then
				if not node.isMultipleChoiceOption then ascUsed = ascUsed + 1 end
			else
				used = used + 1
			end
		end
	end
	return used, ascUsed
end

return M
