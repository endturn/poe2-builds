-- Runs Path of Building PoE2 headless. Usage (cwd must be repo/src):
--   luajit <this file> <action script.lua> [args...]
-- PoB source files begin with a "#@" marker line that this LuaJIT build does not skip,
-- so loadfile/dofile are wrapped to strip it before compiling.
local rawLoadstring = loadstring
local function loadStripped(path)
	local f, err = io.open(path, "r")
	if not f then return nil, err end
	local src = f:read("*a")
	f:close()
	src = src:gsub("^\239\187\191", "", 1)
	src = src:gsub("^#[^\n]*", "", 1)
	return rawLoadstring(src, "@" .. path)
end
function loadfile(path)
	return loadStripped(path)
end
function dofile(path)
	local fn, err = loadStripped(path)
	if not fn then error(err, 2) end
	return fn()
end

local cliArgs = { unpack(arg) }
dofile("HeadlessWrapper.lua")

local action = cliArgs[1]
if action then
	local actionArgs = {}
	for i = 2, #cliArgs do actionArgs[#actionArgs + 1] = cliArgs[i] end
	local fn = assert(loadStripped(action))
	fn(unpack(actionArgs))
end
