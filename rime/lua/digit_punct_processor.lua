-- encoding: utf-8
--- 数字/英文后标点（: / .）直接上屏处理器（无候选框）
-- 放在 hyphen_processor 之后、speller / punctuator / selector 之前：
--   - 中文半角标点模式下，刚输入数字后的 :（含 Shift+;）或数字/英文后的 .（含小键盘 KP_Decimal）直接上屏半角符号；
--   - 拼写中且当前选中的候选以英文或数字结尾时按 .，提交该候选并补上半角 .；
--   - 不进入编码区、不弹候选框；
--   - 其余符号（包括英文后的 : 和其他标点）按当前中英文状态由 punctuator 直接上屏。

local kAccepted, kNoop = 1, 2
local STATE_TTL = 30
local MODIFIERS = {
   [0xFFE1] = true, [0xFFE2] = true, -- Shift_L / Shift_R
   [0xFFE3] = true, [0xFFE4] = true, -- Control_L / Control_R
   [0xFFE5] = true,                  -- Caps_Lock
   [0xFFE6] = true,                  -- Shift_Lock
   [0xFFE7] = true, [0xFFE8] = true, -- Meta_L / Meta_R
   [0xFFE9] = true, [0xFFEA] = true, -- Alt_L / Alt_R
   [0xFFEB] = true, [0xFFEC] = true, -- Super_L / Super_R
   [0xFF7F] = true,                  -- Num_Lock
}

local function is_digit(code)
   return (code >= 0x30 and code <= 0x39) or (code >= 0xFFB0 and code <= 0xFFB9)
end

local function is_period(code)
   return code == 0x2E or code == 0xFFAE
end

local function sep_char(code)
   if code == 0x3A then
      return ":"
   end
   if is_period(code) then
      return "."
   end
   return nil
end

-- 以 ASCII 数字 / 英文字母结尾时返回 "digit" / "letter"，否则返回 nil。
-- 英文和数字后的 . 都直接上屏半角；: 仍只在数字后半角上屏。
local function last_kind_of(text)
   if not text or text == "" then
      return nil
   end
   if text:match("[0-9]$") then
      return "digit"
   end
   if text:match("[A-Za-z]$") then
      return "letter"
   end
   return nil
end

local function candidate_is_ascii_alnum_tail(candidate)
   return candidate ~= nil and last_kind_of(candidate.text) ~= nil
end

local M = {}

function M.init(env)
   env.last_kind = nil
   env.last_kind_time = 0
   env.commit_conn = env.engine.context.commit_notifier:connect(function(ctx)
      local kind = last_kind_of(ctx:get_commit_text())
      if kind then
         env.last_kind = kind
         env.last_kind_time = os.time()
      else
         env.last_kind = nil
      end
   end)
end

function M.fini(env)
   if env.commit_conn then
      env.commit_conn:disconnect()
      env.commit_conn = nil
   end
end

function M.func(key, env)
   if key:release() then
      return kNoop
   end

   local code = key.keycode
   if MODIFIERS[code] then
      return kNoop
   end

   local context = env.engine.context

   if key:ctrl() or key:alt() or key:super() then
      if not context:is_composing() then
         env.last_kind = nil
      end
      return kNoop
   end

   if context:get_option("ascii_mode") or context:get_option("ascii_punct") or context:get_option("full_shape") then
      env.last_kind = nil
      return kNoop
   end

   if context:is_composing() then
      if is_period(code) and candidate_is_ascii_alnum_tail(context:get_selected_candidate()) then
         env.last_kind = nil
         context:commit()
         env.engine:commit_text(".")
         env.last_kind = nil
         return kAccepted
      end
      return kNoop
   end

   if is_digit(code) then
      env.last_kind = "digit"
      env.last_kind_time = os.time()
      return kNoop
   end

   local sep = sep_char(code)
   if sep and env.last_kind and (os.time() - env.last_kind_time) <= STATE_TTL
      and (sep == "." or env.last_kind == "digit") then
      env.engine:commit_text(sep)
      env.last_kind = nil
      return kAccepted
   end

   env.last_kind = nil
   return kNoop
end

return M
