-- Picture viewer for Kimi no Kimochi, Boku no Kokoro (SLPS-02271): shows pictures of BGT.NFP one after another through
-- the game's own loader. tools/pictures.py runs it after warp.lua (SCENE='spc:A0002014'). Needs emu.py --debugger.
--   PICTURES  {'EF034', 'END001', ...}
-- When the script is about to show its first text (its own loads are over by then: a picture asked for while they
-- run never arrives), the VM gets a bytecode program of ours instead (docs/re/scripts.md):
-- bgload, bgloadsync, bgput, bgputsync, then a jump to itself until the shot is taken. Writes <name>.png.

local mem = PCSX.getMemPtr()
local function off(a) return a % 0x200000 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end

local STEP, VM_PTR = 0x800A979C, 0x80119C58
local CODE, NAME = 0x80120000, 0x80120200  -- free RAM (docs/re/exe.md)
local SHOW_FRAMES = 60                     -- the longest transition is shorter

local fn = {}
local function read_functions()
  for a = 0x800AE700, 0x800AEC00, 4 do
    local name = r32(a)
    if name >= 0x80010000 and name < 0x800BD000 then
      local s = {}
      for i = 0, 15 do
        local c = mem[off(name + i)]
        if c == 0 then break end
        s[#s + 1] = string.char(c)
      end
      fn[table.concat(s)] = r32(a + 4)
    end
  end
end

local at
local function put(...)
  for _, b in ipairs({ ... }) do mem[off(at)] = b; at = at + 1 end
end
local function word(v)
  put(v % 256, math.floor(v / 256) % 256, math.floor(v / 65536) % 256, math.floor(v / 16777216) % 256)
end
local function pushi(v) put(0x29); word(v) end
local function call(name, argc)
  pushi(argc)
  put(0x80); word(fn[name])
  put(0x2A, 0)
  if argc > 0 then put(0x31, 15); word(4 * argc) end
end

local spin
local function program(vm, name)
  at = NAME
  put(name:byte(1, #name))
  put(0)
  at = CODE
  put(0x21, 0); word(NAME)  -- r0 = the name
  put(0x28, 0)
  call("bgload", 1)
  pushi(1); call("bgloadsync", 1)
  pushi(1); call("bgput", 1)
  pushi(1); call("bgputsync", 1)
  spin = (at - r32(vm + 0x30)) % 4294967296
  put(0x11); word(spin)
end

local function w32(a, v)
  local keep = at
  at = a
  word(v)
  at = keep
end

local n, since, frame, waiting = 0, nil, 0, false
local function advance(vm)
  n = n + 1
  if not PICTURES[n] then
    L.log("SHOWN " .. (n - 1))
    L.stop()
    return
  end
  program(vm, PICTURES[n])
  since = nil
  w32(vm + 0x44, (CODE - r32(vm + 0x30)) % 4294967296)
end

L.on_exec(STEP, function()
  local vm = r32(VM_PTR)
  if vm < 0x80000000 or vm >= 0x80200000 then return end
  if not fn.bgload then read_functions() end
  local pc = r32(vm + 0x44)
  if n == 0 then
    local a = r32(vm + 0x30) + pc
    if mem[off(a)] == 0x80 then
      local f = r32(a + 1)
      if f == fn.message then
        advance(vm)
      elseif f == fn.dwinput or f == fn.crtframe then  -- the clock over the picture, and the frame that dims it
        w32(vm + 0x44, pc + 5)
      end
    end
  elseif pc == spin then
    since = since or frame
    if waiting then
      waiting = false
      advance(vm)
    end
  end
end)

L.on_frame(function(f)
  frame = f
  if since and not waiting and f - since == SHOW_FRAMES then
    L.shot(PICTURES[n] .. ".png")
    waiting = true
  end
end)
