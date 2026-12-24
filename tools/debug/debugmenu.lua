-- Open the game's own debug menu (docs/re/scenes.md): for 1200 frames from frame ON, main's modes 1-4 lead to mode 0.
-- emu.py ... --script tools/debug/debugmenu.lua --var ON=<frame>
local ffi = require("ffi")
local modes = ffi.cast("uint32_t*", PCSX.getMemPtr() + 0x10300)
local saved
L.on_frame(function(n)
  if n == ON then
    saved = { modes[1], modes[2], modes[3], modes[4] }
    for i = 1, 4 do modes[i] = modes[0] end
    L.log("debug menu on")
  elseif saved and n == ON + 1200 then
    for i = 1, 4 do modes[i] = saved[i] end
    L.log("debug menu off")
  end
end)
