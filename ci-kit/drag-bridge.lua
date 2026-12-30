-- Fresh-authored IE drag bridge (clean-source route). Feature-detect only.
-- Actual IE v16 base was not extracted (flagged-zip blocker); integrate these
-- functions into IE's windowManager/inventory modules, do not replace IE.
-- Generation is CALLER-HELD capability and mandatory: start() returns it
-- only to the starter, complete/claim/cancel require it as an argument.
-- getDraggedItem() omits it for Lua-started drags (another mod cannot steal
-- complete/cancel); vanilla-started drags expose it for IE click-place.
-- finish() bumps it, so reuse after completion/cancel/Esc fails stale.
local ui = require('openmw.ui')
local M = {}
function M.available()
  return ui.getDraggedItem ~= nil and ui.startDrag ~= nil
    and ui.completeDrag ~= nil and ui.cancelDrag ~= nil
end
local function needGeneration(generation)
  if type(generation) ~= 'number' or generation ~= generation
      or generation < 1 or generation > 9007199254740991
      or generation ~= math.floor(generation) then
    return {ok=false, reason='stale-generation'}
  end
  return nil
end
-- Returns {ok, reason, generation, count}; keep generation for completion.
function M.start(object, item, count)
  if not M.available() then return {ok=false, reason='api-missing'} end
  return ui.startDrag{object=object, item=item, count=count}
end
function M.complete(generation, target)
  if not M.available() then return {ok=false, reason='api-missing'} end
  local bad = needGeneration(generation); if bad then return bad end
  return ui.completeDrag{generation=generation, target=target} -- use result.count (may clamp)
end
-- Claim is DISABLED in the engine (claim-disabled): it cannot verify a Lua
-- transfer moved the item rather than copying it (duplication). Complete via
-- an engine target instead. World-drop is a known IE gap until an engine
-- drop target exists; never claim-transfer it. transferFn is never called.
function M.claim(generation, transferFn)
  return {ok=false, reason='claim-disabled', generation=generation}
end
function M.worldDrop(generation)
  return {ok=false, reason='world-drop-unsupported', generation=generation}
end
function M.cancel(generation)
  if not M.available() then return {ok=false, reason='api-missing'} end
  local bad = needGeneration(generation); if bad then return bad end
  local ok, r = pcall(ui.cancelDrag, {generation=generation})
  if not ok then return {ok=false, reason='exception', error=tostring(r), generation=generation} end
  return r
end
-- Returns {ok,width,height,uvRight,uvTop,resource,texture}; use resource as
-- Image props.resource. No dedicated Lua RTT: refresh PER FRAME while the
-- doll is displayed (and after equipment changes); a stale resource shows
-- the last refreshed frame. Same mode gate as activateDoll.
function M.preview(w,h)
  if ui.getCharacterPreview == nil then return {ok=false, reason='api-missing'} end
  return ui.getCharacterPreview{width=w,height=h}
end
function M.activateDoll(x,y,w,h)
  if ui.activateCharacterPreview == nil then return {ok=false, reason='api-missing'} end
  return {ok=ui.activateCharacterPreview{x=x,y=y,width=w,height=h}}
end
return M
