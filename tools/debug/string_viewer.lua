-- String viewer for Kimi no Kimochi, Boku no Kokoro (SLPS-02271).
-- Cold-boots, warps to A0002014 (clean dialogue box), hooks message loader (0x8002D7D0) and
-- messclr (0x8002DA18) to display any list of strings through the game's own dialogue renderer,
-- looping the message+messclr pair for unlimited strings per cold boot.
--
-- Requires emu.py --debugger.
-- Inputs (--var):
--   LIST_FILE='path/to/list.tsv'  -- lines: id<TAB>hex_bytes  (Shift-JIS / game encoding)
--   or STR_ID='id' and STR_HEX='...' for a single string
-- Logs "TEXT <id>" for textcover.py and saves "v_<id>_p<page>.png" for every page shown.

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function r16(a) local o = a % 0x200000; return mem[o] + mem[o+1]*256 end
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o+1]*256 + mem[o+2]*65536 + mem[o+3]*16777216
end
local function w16(a, v) local o = a % 0x200000; mem[o] = v % 256; mem[o+1] = math.floor(v / 256) % 256 end
local function w32(a, v)
  local o = a % 0x200000
  mem[o] = v % 256
  mem[o+1] = math.floor(v / 256) % 256
  mem[o+2] = math.floor(v / 65536) % 256
  mem[o+3] = math.floor(v / 16777216) % 256
end
local function wstr(a, s)
  for i = 1, #s do poke(a + i - 1, s:byte(i)) end
  poke(a + #s, 0)
end

local function hex_to_bytes(h)
  local out = {}
  for b in h:gmatch("%x%x") do out[#out + 1] = tonumber(b, 16) end
  return out
end

local items = {}
if LIST_FILE and LIST_FILE ~= "" then
  local f = io.open(LIST_FILE, "r")
  if not f then error("string_viewer.lua: cannot open LIST_FILE " .. tostring(LIST_FILE)) end
  for line in f:lines() do
    line = line:gsub("\r$", "")
    if line ~= "" and line:sub(1, 1) ~= "#" then
      local id, hex = line:match("^([^\t]+)\t(%x+)$")
      if id and hex then items[#items + 1] = { id = id, bytes = hex_to_bytes(hex) } end
    end
  end
  f:close()
elseif STR_HEX and STR_HEX ~= "" then
  items[1] = { id = STR_ID or "str0", bytes = hex_to_bytes(STR_HEX) }
else
  error("string_viewer.lua: pass --var LIST_FILE='...' or --var STR_HEX='...'")
end
if #items == 0 then error("string_viewer.lua: empty string list") end

local FN_TITLE       = 0x80043FD8
local TASK_TBL_PTR   = 0x800BCE54
local SCRNAME_LIT    = 0x80011220
local VM_CTX_PTR     = 0x80119C58  -- vm->pc at +0x44, vm->sp at +0x84
local MSG_BUF        = 0x800DEE7C  -- active dialogue text buffer
local MSG_POS        = 0x800DDDCE  -- u16 current read offset inside MSG_BUF
local MSG_DONE       = 0x800DF0FC  -- s16 non-zero when message finished
local SCRATCH_ARGV   = 0x80120080  -- inside verified unused 0x8011E000..0x8012DFFF region
local SCRATCH_STR    = 0x80120100

local function find_task(target_fn)
  local tbl = r32(TASK_TBL_PTR)
  if tbl < 0x80000000 or tbl >= 0x80200000 then return nil end
  for i = 0, 95 do
    local base = tbl + i * 0x94
    if r16(base) ~= 0 and r32(base + 4) == target_fn then return base end
  end
  return nil
end

local warped = false
local need_restore_lit = false
local idx = 0
local cur_id = nil
local cur_page = 0
local last_wait_pos = -1
local shot_at = nil
local loop_pc = nil
local loop_sp = nil
local finished = false

-- Hook 1: message text loader 0x8002D7D0(argc=$a0, argv=$a1)
L.on_exec(0x8002D7D0, function()
  if not warped or finished then return end
  idx = idx + 1
  if idx > #items then
    finished = true
    L.stop()
    return
  end
  local it = items[idx]
  cur_id = it.id
  cur_page = 1
  last_wait_pos = -1
  shot_at = nil
  local b = it.bytes
  local n = #b
  for i = 1, n do poke(SCRATCH_STR + i - 1, b[i]) end
  -- Ensure string ends with page-wait (● = 0x81 0x9C) if it doesn't end in ▼ (0x81A5) or ● (0x819C)
  local ends_wait = (n >= 2 and b[n - 1] == 0x81 and (b[n] == 0x9C or b[n] == 0xA5))
  if not ends_wait then
    poke(SCRATCH_STR + n, 0x81)
    poke(SCRATCH_STR + n + 1, 0x9C)
    n = n + 2
  end
  poke(SCRATCH_STR + n, 0)
  w32(SCRATCH_ARGV, SCRATCH_STR)
  local regs = PCSX.getRegisters()
  regs.GPR.n.a0 = 1
  regs.GPR.n.a1 = SCRATCH_ARGV
  L.log("TEXT " .. cur_id)
end)

-- Hook 2: messclr (0x8002DA18) — anchor after string #1, then loop VM PC/SP for all later strings
L.on_exec(0x8002DA18, function()
  if not warped or finished or idx == 0 then return end
  local vm = r32(VM_CTX_PTR)
  if vm < 0x80000000 or vm >= 0x80200000 then return end
  if idx >= #items then
    finished = true
    L.stop()
    return
  end
  if loop_pc == nil then
    loop_pc = r32(vm + 0x44)
    loop_sp = r32(vm + 0x84)
    L.log(string.format("VIEWER_LOOP_ANCHOR pc=%08X sp=%08X", loop_pc, loop_sp))
  else
    w32(vm + 0x44, loop_pc)
    w32(vm + 0x84, loop_sp)
  end
end)

L.on_frame(function(n)
  if warped then w16(0x800DDDC6, 0); w16(0x800DDDD2, 0) end  -- typing speed (@T) and its countdown

  if not warped then
    local t = find_task(FN_TITLE)
    if t and r16(t + 0x10) == 0x20 then
      local rv = r32(t + 0x14 + 0x60)
      local p5c = r32(t + 0x14 + 0x5c)
      if p5c >= 0x80000000 and p5c < 0x80200000 then w16(p5c, 0) end
      wstr(SCRNAME_LIT, "A0002014")
      if rv >= 0x80000000 and rv < 0x80200000 then w32(rv, 2) end
      w16(t + 0x10, 0x100)
      warped = true
      need_restore_lit = true
      L.log("WARP string_viewer (A0002014) frame " .. n)
    end
  end

  if need_restore_lit and not find_task(FN_TITLE) then
    wstr(SCRNAME_LIT, "_MAP_SYS")
    need_restore_lit = false
  end

  -- Detect page-wait directly from MSG_BUF[MSG_POS] == ▼ (0x81A5) or ● (0x819C)
  if warped and cur_id and not finished and r16(MSG_DONE) == 0 then
    local pos = r16(MSG_POS)
    if pos ~= last_wait_pos and shot_at == nil then
      local b0 = peek(MSG_BUF + pos)
      local b1 = peek(MSG_BUF + pos + 1)
      if b0 == 0x81 and (b1 == 0xA5 or b1 == 0x9C) then
        last_wait_pos = pos
        shot_at = n + 6
      end
    end
  end

  if shot_at and n >= shot_at then
    L.shot(string.format("v_%s_p%d.png", cur_id, cur_page))
    cur_page = cur_page + 1
    shot_at = nil
    L.press("circle", 6)
  end
end)
