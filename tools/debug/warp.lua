-- Debug warp: from a cold boot, land on any scene, voice line, choice, battle, menu, movie or ending by name.
--   emu.py build/metamorv_d1_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='s105_op2f'" --frames 6000
-- Names (docs/re/scenes.md has the opcodes; scenes_d1.tsv and scenes_d2.tsv list every name worth a tour):
--   s105            story scene 105 from its start
--   s105_c1025      scene 105 where it plays voice clip 1025, with the background and characters it has there
--   s105_op2f[_2]   scene 105 at its first [second] opcode 2F (2F choice, 0A eyecatch, 31 battle briefing, 34 way out)
--   clip_1001       the voice clip viewer: clip 1001, then each next clip of that file, one after another
--   battle_3        the battle of episode 3 (7 = special episode)
--   title, menu_N, item_N, movie_N, debug    see KINDS below
-- Options (--var NAME=1): RUN (keep running to --frames; default is to stop once the scene shows), ALL (every gallery entry
--   unlocked), REAL (play up to a mid-scene point at normal speed instead of skipping its waits), COUNT=n (clips to view)
-- scene_states.py passes SCENE_FLAG/SCENE_VAL: SCENE_OK also needs the scene to be running and the screen lit.
local ffi = require("ffi")
local ram = PCSX.getMemPtr()
local function u8(a) return ram[a % 0x200000] end
local function u16(a) return u8(a) + u8(a + 1) * 256 end
local function u32(a) return u16(a) + u16(a + 2) * 65536 end
local function p8(a, v) ram[a % 0x200000] = v end
local function p32(a, v) for i = 0, 3 do p8(a + i, math.floor(v / 256 ^ i) % 256) end end

local MODES = 0x80010300                       -- main loop: handlers of modes 0-4
local DEBUG, BATTLE, STORY, TITLE, MOVIE = 0x800130D8, 0x800130EC, 0x80013100, 0x80013114, 0x80013128
local BLOCK, BATTLE_BLOCK, SEEN, SAVE1 = 0x801F7000, 0x801F7100, 0x801F7200, 0x801F6300
local CODE, PC = 0x80150000, 0x80073E4C        -- scene bytecode and the interpreter's position
local STATE = 0x80073D75                       -- title mode: which screen
local PAUSE = 0x80073EB1                       -- story mode: 1 = eyecatch waiting, 2.. = its pause menu
local STUB = 0x800C5000                        -- free RAM behind the subtitles (docs/re/files.md)
local SUBS, SUBS_PTR, SUBS_BUF = 0x800B2300, 0x800B2304, 0x800BF000   -- asm/subs.asm: PAYLOAD, scene_ptr, SCENE_BUF

-- opcode lengths: the same table as tools/scenes.py, read from it so there is one copy
local LEN = {}
for op, n in io.open(ROOT .. "tools/scenes.py"):read("*a"):match("LENGTH = (%b{})"):gmatch("0x(%x%x): *(%d+)") do
  LEN[tonumber(op, 16)] = tonumber(n)
end

local iso = PCSX.getCurrentIso():createReader()
local DISC = iso:open("SLPS_016.27;1"):failed() and 1 or 2

-- one scene's bytecode, from the disc in the drive; needs the EXE in RAM for the index
local function bytecode(id)
  local dir, n = DISC == 1 and 0x80059DD0 or 0x8005A508, DISC == 1 and 0x9A or 0xBD
  for i = 0, n - 1 do
    if u16(dir + i * 12) == id then
      local s = tostring(iso:open("STR.D;1"):readAt(0x2000, u32(dir + i * 12 + 4)))
      return function(o) return s:byte(o + 1) end
    end
  end
  error("warp.lua: scene " .. id .. " is not on disc " .. DISC)
end

-- ops that wait for the player, jump or leave: playing on from before one may never reach the point after it
local BLOCKS = {}
for _, op in ipairs({ 0x03, 0x08, 0x0A, 0x0C, 0x19, 0x27, 0x30, 0x31, 0x33, 0x34, 0x3C }) do BLOCKS[op] = true end

local LOADS = {}                               -- ops that load or drop a character picture
for _, op in ipairs({ 0x04, 0x06, 0x0D, 0x0E, 0x0F, 0x11, 0x12, 0x17 }) do LOADS[op] = true end

-- walk the scene to the anchor; returns its offset, where to start (the last background change before it, so that the
-- characters get loaded, or the last blocking op), the backgrounds loaded and shown at that start, op 10's value, and
-- the bytes of the character loads between that background change and a blocking op, to be replayed first
local function find(id, want, nth)
  local b, pc, bg, op10 = bytecode(id), 0, { 0, 0, 0, 0 }, 0
  local loads, form = {}                       -- form: op 2D's value, which choice pictures (2F) are loaded
  local start = { 0, bg, 0, 0, {} }
  while pc < 0x2000 do
    local op = b(pc)
    if want(op, b, pc) then
      nth = nth - 1
      if nth == 0 then return pc, unpack(start) end
    end
    local after = pc + (LEN[op] or error(("warp.lua: scene %d: bad opcode at %x"):format(id, pc)))
    if op == 0x0B then
      bg = {}
      for i = 0, 3 do bg[i + 1] = b(pc + 1 + i * 2) * 256 + b(pc + 2 + i * 2) end
    elseif op == 0x00 then
      loads = form and { 0x2D, form } or {}    -- a new background drops the characters, not the choice pictures
      start = { pc, bg, b(pc + 1), op10, { unpack(loads) } }
    elseif op == 0x10 then op10 = b(pc + 1)
    elseif op == 0x2D then
      form = b(pc + 1)
      loads[#loads + 1], loads[#loads + 2] = op, form
    elseif LOADS[op] then for o = pc, after - 1 do loads[#loads + 1] = b(o) end
    elseif BLOCKS[op] then start = { after, bg, start[3], op10, { unpack(loads) } } end
    pc = after
  end
  error("warp.lua: no such point: " .. SCENE)
end

local pokes = {}                               -- address -> byte, written by the stub right before the mode starts
local function set(a, ...) for i, v in ipairs({ ... }) do pokes[a + i - 1] = v end end
local function set16(a, v) set(a, v % 256, math.floor(v / 256)) end
local function set32(a, v) set16(a, v % 65536) set16(a + 2, math.floor(v / 65536)) end
local LOADER = STUB + 0x3000
local function block(at, id)                   -- the 128-byte game state a save slot holds
  for i = 0, 0x7F do pokes[at + i] = 0 end
  for i = 0, 3 do set16(at + i * 2, 100) end   -- trust; the debug menu's own default
  set16(at + 0xC, id)
  set(at + 0x24, math.floor(id / 100))
  set(at + 0x26, 1)
end

-- KINDS: name pattern -> function(captures) returning the mode handler and a function "is it there yet"
local function running(id, from)
  return function()
    local pc = u32(PC) - CODE
    return u16(BLOCK + 0xC) == id and pc > from and pc < 0x2000
  end
end
local tick                                     -- a kind may set it: runs every frame once the mode has started
local function resume(id, want, nth)          -- the game's own "continue from a save" path, with a made-up slot
  local off, start, bg, shown, op10, loads = find(id, want, nth)
  block(BLOCK, id)
  block(SAVE1, id)
  for i = 0, 11 do pokes[SAVE1 + 0x18 + i] = 1 end   -- all 12 keywords, for the briefing before a battle
  if #loads > 0 then                           -- first run the character loads from a scrap of bytecode, then the scene
    set(LOADER, 0x05, 0, 2, unpack(loads))
    set(LOADER + 3 + #loads, 0xFF)
  end
  set32(SAVE1 + 8, #loads > 0 and LOADER or CODE + start)
  set(SAVE1 + 0xE, shown)
  for i = 0, 3 do set16(SAVE1 + 0x10 + i * 2, bg[i + 1]) end
  set(SAVE1 + 0x2A, op10)
  set(0x80073E62, 1)
  set(0x80073E9D, 0) -- save page
  set(0x80073E9F, 0) -- save slot
  local past = running(id, off)
  tick = function()
    local pc = u32(PC)
    if #loads > 0 and pc >= LOADER and pc <= LOADER + 3 + #loads then p32(BLOCK + 8, CODE + start) end  -- op FF goes there
    if not REAL then                           -- on the way there, cut waits to a frame and don't wait for voices
      if pc < CODE + start or pc >= CODE + off then return end
      if u16(0x80073E48) > 1 then p8(0x80073E48, 1) p8(0x80073E49, 0) end
      if u8(pc) == 0x01 and u8(0x80073DA8) == 1 then p32(PC, pc + 1) end
    end
  end
  return STORY, function() return past() or u32(PC) == CODE + off and u8(PAUSE) == 1 end  -- an eyecatch waits on its op
end
local pressed = 0
local function press(b, n)
  if n - pressed < 30 then return false end
  pressed = n
  L.press(b, 6)
  return true
end
local IDLE, ITEM, PROFILE, CARD, MUSIC = 10, 13, 0x5D, 0x5F, 100
-- title mode: skip the logos, then do what `steps` says for each menu state; there once STATE == goal and `at` holds
local function title(goal, steps, at)
  tick = function(n)
    local s = u8(STATE)
    if ALL and s == IDLE then for i = 0, 25 do p8(SEEN + i, 1) end end   -- the card check at the start clears them
    if s == 8 then press("start", n) end
    if steps[s] and not (s == goal and (not at or at())) then steps[s](n) end
  end
  return TITLE, function() return u8(STATE) == goal and (not at or at()) end
end
local function choose(item) return function(n) p8(0x80073EB2, item) press("circle", n) end end
local function pick(addr, v) return function(n) p8(addr, v) press("circle", n) end end
-- in-story pause menu: Start at an eyecatch; `item` nil stays on the menu itself (state 4), else opens that item
local function pause(item)
  local id = DISC == 1 and 202 or 502
  local mode, on = resume(id, function(o) return o == 0x0A end, 1)
  local opened, go = nil, tick
  tick = function(n)
    go(n)
    if u8(PAUSE) == 1 then press("start", n)
    elseif u8(PAUSE) == 4 and item and not opened then
      p8(0x80073EB2, item)
      opened = press("circle", n)
    end
  end
  return mode, function()
    if item then return opened and u8(PAUSE) > 5 end
    return u8(PAUSE) == 4
  end
end
local function goto_op(id, op)                 -- argument of the scene's first `op` (34: way, then the scene id)
  local b, pc = bytecode(id), 0
  while b(pc) ~= op do pc = pc + LEN[b(pc)] end
  return b(pc + 2) * 256 + b(pc + 3)
end
-- battle: FIGHT 1 = choosing a member, 3 = choosing the attack; QUEUE = the movies about to play, 0 ends it
local FIGHT, MEMBER, QUEUE = 0x80073F5E, 0x80073F5D, 0x80079F90
local function film() return u8(0x80073FA5) ~= 0 end
local settle = SETTLE or 60                    -- frames the screen must hold before the run stops
local function battle(ep)
  ep = tonumber(ep)
  local id = ({ 114, 211, 313, 414, 513, 615, 718 })[ep]
  block(BLOCK, goto_op(id, 0x34))              -- the scene after the fight
  set(BLOCK + 0x24, ep)
  set(BATTLE_BLOCK, 1, 1, 1, 3, 0, 0, 0, 0, 0, 4)   -- both keyword attacks open, three stars
  return BATTLE
end
local KINDS = {
  { "^title$", function() return TITLE, function() return u8(STATE) == 8 end end },
  { "^menu$", function() return title(IDLE, {}) end },
  { "^item_(%d)$", function(i)                 -- 1 sound, 2 load, 3 cursor, 7 vibration
    return title(ITEM, { [IDLE] = choose(tonumber(i)) })
  end },
  { "^profiles$", function() return title(PROFILE, { [IDLE] = choose(4) }) end },
  { "^profile_(%d+)$", function(i)
    ALL = 1
    return title(CARD, { [IDLE] = choose(4), [PROFILE] = pick(0x80073D79, tonumber(i)) },
      function() return u8(0x80073D84) == 0x10 end)  -- the card's picture is loaded
  end },
  { "^music_(%d)$", function(i)                -- 8 pages of 6 tracks
    i = tonumber(i)
    return title(MUSIC, { [IDLE] = choose(5), [MUSIC] = function(n) press("right", n) end },
      function() return u8(0x80073D7A) == i end)
  end },
  { "^movie_(%d)$", function(i)                -- 0 opening, 1 new game / next episode, 2 battle
    set(BATTLE_BLOCK + 9, 1)
    set(BATTLE_BLOCK + 0xC, tonumber(i))
    set16(BLOCK + 0xC, 101)
    set(BLOCK + 0x24, 1)
    return MOVIE, function() return true end
  end },
  { "^battle_(%d)$", function(ep) return battle(ep), function() return u8(FIGHT) == 1 and not film() end end },
  { "^battle_(%d)_(%d)$", function(ep, member) -- that party member's list of attacks (counted from the left)
    tick = function(n)
      if u8(FIGHT) ~= 1 or film() then return end
      press(u8(MEMBER) == tonumber(member) and "circle" or "right", n)
    end
    return battle(ep), function() return u8(FIGHT) == 3 and u8(MEMBER) == tonumber(member) and not film() end
  end },
  { "^film_(%d)_(%d+)$", function(ep, k)       -- battle movie 1-31 of that episode (table in B.D, docs/re/scenes.md)
    local sent
    settle = 20                                -- the shortest one lasts about 64 frames
    tick = function()
      if not sent and u8(FIGHT) == 1 and not film() then
        p32(QUEUE, tonumber(k))
        sent = true
      end
    end
    return battle(ep), function() return sent and film() and u8(QUEUE) == tonumber(k) end
  end },
  { "^pause$", function() return pause() end },
  { "^pause_(%d)$", function(i) return pause(tonumber(i)) end },
  { "^save_(%a+)$", function(what)              -- really saves to slot 1: ask, done, over (= overwrite it?)
    local mode, menu, saved = pause(0), tick, false
    tick = function(n)
      local s = u8(PAUSE)
      if s < 6 then return menu(n) end
      if s == 12 then saved = true end
      if s == 8 and not (saved and what == "done") or s == 10 and what ~= "ask" and not saved then press("circle", n) end
    end
    return mode, function()
      if what == "done" then return saved and u8(PAUSE) == 8 end
      return u8(PAUSE) == 10 and (what == "ask" or saved)
    end
  end },
  { "^load_ask$", function()
    return title(15, { [IDLE] = choose(2), [ITEM] = pick(0x801F7306, 1) })   -- "slot 1 is in use"
  end },
  { "^clip_(%d+)$", function(first)           -- bytecode of our own: play, wait for the end, next
    first = tonumber(first)
    local at, list = STUB + 0x4000, {}
    local tab = 0x8005E6DC + (math.floor(first / 1000) - 1) * 12
    for i = 0, u8(tab + 8) - 1 do
      local id = u32(u32(tab + 4) + i * 12)
      if id >= first then list[#list + 1] = id end
    end
    table.sort(list)
    if list[1] ~= first then error("warp.lua: no clip " .. first) end
    while #list > (COUNT or 1) do table.remove(list) end
    set(at, 0x05, 0, 30)
    at = at + 3
    for i, id in ipairs(list) do
      set(at + (i - 1) * 7, 0x21, math.floor(id / 256), id % 256, 0x01, 0x05, 0, 30)
    end
    local stop = at + #list * 7
    set(stop, 0x05, 0xFF, 0xFF)
    local mode = resume(DISC == 1 and 202 or 502, function(o) return o == 0x21 end, 1)
    set32(SAVE1 + 8, at - 3)
    local cur, given
    tick = function(n)
      -- the clips are not this scene's: during the wait before each one, hand the game that clip's own subtitles
      local pc = u32(PC)
      local nxt = list[math.floor((pc - at + 3) / 7) + 1]
      if pc >= at - 3 and pc <= stop and (pc - at + 3) % 7 == 0 and nxt ~= given and u32(SUBS) == 0x53425553 then
        given = nxt
        local f = nxt and io.open(ROOT .. (LISTS or "work/asm_en/clips/") .. nxt .. ".bin", "rb")
        p32(SUBS_PTR, f and SUBS_BUF or 0)
        if f then
          local s = f:read("*a")
          f:close()
          for i = 1, #s do p8(SUBS_BUF + i - 1, s:byte(i)) end
        end
      end
      local i = math.floor((u32(PC) - at) / 7) + 1
      if i ~= cur and list[i] and u32(PC) >= at then
        cur = i
        L.log("CLIP " .. list[i] .. " frame " .. n)
      end
    end
    return mode, function() return u32(PC) > at and (#list == 1 or u32(PC) >= stop) end
  end },
  { "^s(%d+)$", function(id)
    id = tonumber(id)
    block(BLOCK, id)
    -- there once it reaches its first wait, voice or menu: before that the loading picture is still up
    local waits = { [0x01] = 1, [0x03] = 1, [0x05] = 1, [0x08] = 1, [0x0A] = 1, [0x21] = 1, [0x31] = 1 }
    local off = find(id, function(o) return waits[o] end, 1)
    return STORY, running(id, off - 1)
  end },
  { "^swap$", function()                       -- disc 1: end of the special episode, "put in disc 2"
    block(BLOCK, 400)
    tick = function(n) if u8(PAUSE) == 1 then press("circle", n) end end
    return STORY, function() return u8(PAUSE) >= 0x19 end
  end },
  { "^s(%d+)_c(%d+)$", function(id, clip)
    clip = tonumber(clip)
    return resume(tonumber(id), function(op, b, pc) return op == 0x21 and b(pc + 1) * 256 + b(pc + 2) == clip end, 1)
  end },
  { "^s(%d+)_op(%x%x)_?(%d*)$", function(id, op, nth)
    op = tonumber(op, 16)
    return resume(tonumber(id), function(o) return o == op end, tonumber(nth) or 1)
  end },
  { "^debug$", function() return DEBUG, function() return true end end },
}

local ready
local function install()
  local handler
  for _, k in ipairs(KINDS) do
    local cap = { SCENE:match(k[1]) }
    if cap[1] then handler, ready = k[2](unpack(cap)) break end
  end
  if not handler then error("warp.lua: no scene " .. tostring(SCENE)) end
  pokes[STUB] = 1                              -- "the stub ran"
  local at = STUB + 16
  local function op(w) p32(at, w) at = at + 4 end
  op(0x0C000000 + 0x39304 / 4 + 0x4000000 * 0) -- jal: the game's own "which disc is in" check
  op(0)
  for a, v in pairs(pokes) do
    op(0x3C080000 + math.floor(a / 65536))     -- lui t0
    op(0x35080000 + a % 65536)                 -- ori t0
    op(0x24090000 + v)                         -- addiu t1
    op(0xA1090000)                             -- sb t1, 0(t0)
  end
  op(0x08000000 + (handler % 0x10000000) / 4)  -- j handler
  op(0)
  p8(STUB, 0)
  for i = 0, 4 do p32(MODES + i * 4, STUB + 16) end
end

local function lit()                           -- at least 1 pixel in 200 isn't near black
  local s = PCSX.GPU.takeScreenShot()
  local d, n, on = tostring(s.data), 0, 0
  local step = tonumber(s.bpp) == 0 and 2 or 3
  for i = 1, #d - 2, step * 13 do
    n = n + 1
    local v = d:byte(i) + d:byte(i + 1) * 256
    if step == 3 and d:byte(i) + d:byte(i + 1) + d:byte(i + 2) > 60
        or step == 2 and v % 32 + math.floor(v / 32) % 32 + math.floor(v / 1024) % 32 > 8 then on = on + 1 end
  end
  return n > 0 and on * 200 > n
end

local handlers = { DEBUG, BATTLE, STORY, TITLE, MOVIE }
local phase, last, shown, okAt = SCENE and SCENE ~= "" and "boot" or "on", nil, false, nil
L.on_frame(function(n)
  if phase == "boot" then
    if u32(MODES) == DEBUG and u8(0x80073CC1) == 66 then  -- "\B.D", near the end of the EXE: all loaded
      install()
      phase = "wait"
    end
    return
  elseif phase == "wait" then
    if u8(STUB) ~= 1 then return end
    for i, h in ipairs(handlers) do p32(MODES + i * 4 - 4, h) end
    phase = "on"
    L.log("WARP " .. SCENE .. " disc " .. DISC .. " frame " .. n)
  end
  if tick then tick(n) end
  if SCENE_FLAG and n % 10 == 0 then
    local ok = u8(SCENE_FLAG) == SCENE_VAL and (not ready or ready())
    shown = ok and (shown or lit())
    ok = ok and shown
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last, okAt = ok, n
    elseif ok and not RUN and n - okAt >= settle and lit() then
      L.stop()
    end
  end
end)
