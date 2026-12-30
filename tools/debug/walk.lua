-- Script walker for Kimi no Kimochi, Boku no Kokoro (SLPS-02271): one cold boot plays every line of one .SPC module
-- through the game's own code, from the disc under test. tools/walk.py runs it after warp.lua (SCENE='spc:<NAME>').
--
-- The script VM (docs/re/scripts.md) takes no jump, so both sides of every branch run, in file order, with the
-- pictures and portraits the script loads. Needs emu.py --debugger.
--   MAP_FILE  lines "<syscall pc, hex>\t<string numbers, hex, comma separated>\t<label>" of the module's text calls
--   AVOID     {[pc]=true}: calls to leave out. A picture call can wait for ever for a load of the branch not meant to run;
--             tools/walk.py adds it from the STUCK line and runs the module again
-- Writes b<nnn>.png per text box (its last state before it is cleared) and c<nnn>.png per choice; logs
-- "TEXT <number>" (textcover.py), "BOX b<nnn> <label>...", "STUCK <call> at <pc>" and "WALKED <n> calls".

local mem = PCSX.getMemPtr()
local function off(a) return a % 0x200000 end
local function r16(a) local o = off(a); return mem[o] + mem[o + 1] * 256 end
local function r32(a) return r16(a) + r16(a + 2) * 65536 end
local function w16(a, v) local o = off(a); mem[o] = v % 256; mem[o + 1] = math.floor(v / 256) % 256 end
local function w32(a, v) w16(a, v % 65536); w16(a + 2, math.floor(v / 65536) % 65536) end
local function cstr(a)
  local out = {}
  for i = 0, 31 do
    local c = mem[off(a + i)]
    if c == 0 then break end
    out[#out + 1] = string.char(c)
  end
  return table.concat(out)
end

local STEP = 0x800A979C        -- VM runner, about to execute one instruction
local VM_PTR = 0x80119C58      -- +0x30 code buffer, +0x44 pc, +0x84 sp
local SCRIPT_NAME = 0x80119C40
local TASKS = 0x800BCE54
local FN_CHOICE = 0x8002F9D4
local MSG_BUF, MSG_POS, MSG_DONE = 0x800DEE7C, 0x800DDDCE, 0x800DF0FC
local TYPE_SPEED, TYPE_WAIT = 0x800DDDC6, 0x800DDDD2
local CLEAR = 0x80030940
local SPIN, WIPE = 0x80120000, 0x80120010  -- two bytecode snippets in free RAM (docs/re/exe.md)
local TEXT_CALLS = { [0x800308D0] = "message", [0x800309A4] = "choice", [0x80030A18] = "choice", [0x800339D0] = "bubble" }

-- Depth of the fades (filterpri): 56 and more lie over the text at a chapter's end, where the walker goes on.
local FADE_DEPTH, UNDER_TEXT = 0x800E79AA, 24

-- Calls that leave the module, wait for a person or for the voice chip, or black the screen out at a branch's end.
local SKIP = {}
for name in ("exec scrout staffroll tsk_title tsk_map tsk_myroom tsk_save tsk_debug gamemodeselect hyouiinit setending "
  .. "xaplay xaplaysync xastop wait waitsync setsys setdiary setschedule setmeet scrgrb "
  .. "vram2texture"):gmatch("%S+") do SKIP[name] = true end
local skipped, functions = {}, {}
local function read_functions()
  for a = 0x800AE700, 0x800AEC00, 4 do  -- pairs of name pointer and function
    local name, fn = r32(a), r32(a + 4)
    if name >= 0x80010000 and name < 0x800BD000 and fn >= 0x80013000 and fn < 0x800AE000 then
      local s = cstr(name)
      if s:match("^[a-z][%w_]+$") then functions[fn] = s; if SKIP[s] then skipped[fn] = true end end
    end
  end
  functions[0x800ACFDC] = "exec"; skipped[0x800ACFDC] = true
end

local texts = {}
for line in io.lines(MAP_FILE) do
  local pc, numbers, label = line:match("^(%x+)\t([%x,]+)\t([^\r]+)")
  if pc then texts[tonumber(pc, 16)] = { numbers = numbers, label = label } end
end

local want = SCENE:match("^spc:(.+)$")
local active, finished = false, false
local box, choices, calls = 1, 0, 0
local dirty, shot_done = false, false   -- text on screen; that text already shot
local menu = false                      -- choices on screen: they stay until the script clears the box
local hold, after = nil, nil            -- frame until which the VM spins; what to do then
local resume_pc, framed = nil, false
local last_op, last_frame = nil, 0
local wait_pos, press_at = -1, nil
local frame = 0

local function task(fn)
  local t = r32(TASKS)
  if t < 0x80000000 or t >= 0x80200000 then return nil end
  for i = 0, 95 do
    local b = t + i * 0x94
    if r16(b) ~= 0 and r32(b + 4) == fn then return b end
  end
end

local function shoot_box()
  L.shot(string.format("b%03d.png", box))
  shot_done = true
end

local function snippets()
  w32(SPIN, 0x11)  -- JMP to itself; its address is filled in per VM
  for i, b in ipairs({ 0x29, 0, 0, 0, 0, 0x80, CLEAR % 256, math.floor(CLEAR / 256) % 256,
                       math.floor(CLEAR / 65536) % 256, math.floor(CLEAR / 16777216), 0x2A, 0 }) do
    mem[off(WIPE + i - 1)] = b
  end
end

local function rel(vm, a) return (a - r32(vm + 0x30)) % 4294967296 end

local function spin(vm, frames, fn)
  local at = rel(vm, SPIN)
  mem[off(SPIN)] = 0x11
  w32(SPIN + 1, at)
  hold, after = frame + frames, fn
  w32(vm + 0x44, at)
end

L.on_exec(STEP, function()
  if finished then return end
  local vm = r32(VM_PTR)
  if vm < 0x80000000 or vm >= 0x80200000 then return end
  if not active then
    if cstr(SCRIPT_NAME) ~= want then return end
    active = true
    read_functions()
    snippets()
    L.log("WALK " .. want .. " frame " .. frame)
  end
  local base = r32(vm + 0x30)
  local pc = r32(vm + 0x44)
  last_frame = frame

  if pc == rel(vm, SPIN) then
    if frame < hold then return end
    pc, resume_pc = resume_pc, nil
    if after then after() end
    hold, after = nil, nil
  elseif pc == rel(vm, WIPE + 12) then
    pc, resume_pc = resume_pc, nil
    box = box + 1
    dirty, shot_done = false, false
  elseif pc >= 0x40000 then
    return  -- inside the wipe snippet
  end

  while true do
    local op = mem[off(base + pc)]
    if dirty and not shot_done and (op == 0x11 or op == 0x8F or op == 0x80 and r32(base + pc + 1) == CLEAR) then
      resume_pc = pc
      return spin(vm, 14, shoot_box)
    end
    if (op == 0x11 or op == 0x8F or op == 0x14) and (dirty or menu) then  -- the other branch starts on an empty box
      resume_pc = pc
      menu = false
      w32(vm + 0x44, rel(vm, WIPE))
      return
    end
    if op == 0x11 or op == 0x13 then pc = pc + 5
    elseif op == 0x12 then pc = pc + 6
    elseif op == 0x14 then pc = pc + 1
    elseif op == 0x15 then pc = pc + 3 + 8 * mem[off(base + pc + 2)]
    elseif op == 0x8F or op == 0 then
      if op == 0x8F and mem[off(base + pc + 1)] ~= 0 then pc = pc + 1  -- code goes on after a HALT
      else
        finished = true
        L.log("WALKED " .. calls .. " calls, frame " .. frame)
        w32(vm + 0x44, pc)
        L.stop()
        return
      end
    elseif op == 0x80 then
      local fn = r32(base + pc + 1)
      if r16(FADE_DEPTH) > UNDER_TEXT then w16(FADE_DEPTH, UNDER_TEXT) end
      local name = functions[fn] or string.format("%08X", fn)
      last_op = string.format("%s at %X", name, pc)
      if skipped[fn] or AVOID[pc] or name == "crtframe" and framed then
        pc = pc + 5
      else
        framed = framed or name == "crtframe"  -- the first one opens the screen; a later one may close it for a branch
        if fn == CLEAR then box = box + 1; dirty, shot_done, menu = false, false, false end
        local kind = TEXT_CALLS[fn]
        if kind then
          calls = calls + 1
          local t = texts[pc]
          if t then
            for number in t.numbers:gmatch("%x+") do L.log("TEXT " .. number) end
            if kind == "choice" then
              choices = choices + 1
              L.log(string.format("BOX c%03d %s", choices, t.label))
            else
              L.log(string.format("BOX b%03d %s", box, t.label))
            end
          end
          if kind == "choice" then menu = true else dirty, shot_done, wait_pos = true, false, -1 end
        end
        break
      end
    else
      break
    end
  end
  w32(vm + 0x44, pc)
end)

local choice_seen
L.on_frame(function(n)
  frame = n
  if not active or finished then return end
  w16(TYPE_SPEED, 0)
  w16(TYPE_WAIT, 0)
  if press_at and n >= press_at then
    if press_at_choice then L.shot(string.format("c%03d.png", choices)) else shoot_box() end
    press_at, press_at_choice = nil, nil
    L.press("circle", 5)
    return
  end
  if press_at then return end
  local choice = task(FN_CHOICE)
  if choice then
    if choice_seen ~= choices then
      choice_seen, press_at, press_at_choice = choices, n + 60, true
    elseif n % 60 == 0 then L.press("circle", 5) end
    return
  end
  if r16(MSG_DONE) == 0 and dirty then
    local pos = r16(MSG_POS)
    local a, b = mem[off(MSG_BUF + pos)], mem[off(MSG_BUF + pos + 1)]
    if a == 0x81 and (b == 0xA5 or b == 0x9C) then
      if pos ~= wait_pos then wait_pos, press_at = pos, n + 14  -- the last glyphs are uploaded after the text pointer
      elseif n % 40 == 0 then L.press("circle", 5) end
    end
  end
  if n - last_frame > 780 then  -- where the game waits, for whoever looks into a hang
    local r = PCSX.getRegisters()
    L.log(string.format("AT pc %08X ra %08X", tonumber(r.pc) % 4294967296, tonumber(r.GPR.n.ra) % 4294967296))
  end
  if n - last_frame > 800 then
    L.log("STUCK " .. tostring(last_op) .. ", box " .. box .. ", frame " .. n)
    finished = true
    L.stop()
  end
end)
