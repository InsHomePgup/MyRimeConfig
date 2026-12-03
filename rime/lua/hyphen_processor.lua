-- encoding: utf-8
--- 连字符英文/代码串处理器（支持在中文状态下直接输入 form-item、el-button、v-model、utf-8 等）
-- 放在 key_binder 之后、speller 之前：
--   - 正在翻页（第 2 页起）时，key_binder 先把 - 当成 Page_Up 消费掉；
--   - 未翻页时，字母/数字串后按 - 不再触发“首选顶屏 + -”，而是把 - 及后续字母/数字/-/_ 继续留在编码区，
--     交由 hyphen_segmentor / hyphen_translator 作为整串候选（按空格或回车上屏）。

local kAccepted, kNoop = 1, 2

local function func(key, env)
   if key:release() or key:ctrl() or key:alt() or key:super() then
      return kNoop
   end
   local code = key.keycode
   if code < 32 or code > 126 then
      return kNoop
   end
   local context = env.engine.context
   if not context:is_composing() or context:get_option("ascii_mode") then
      return kNoop
   end
   local ch = string.char(code)
   local input = context.input
   if ch == "-" and input:match("^[A-Za-z][A-Za-z0-9_-]*$") then
      context:push_input("-")
      return kAccepted
   end
   if input:match("^[A-Za-z][A-Za-z0-9_-]*-") and ch:match("^[A-Za-z0-9_-]$") then
      context:push_input(ch)
      return kAccepted
   end
   return kNoop
end

return func
