-- encoding: utf-8
--- 繁体双拼方案上屏转繁处理器（候选保持简体，上屏时按 traditionalize 配置转繁体）
-- 放在 digit_punct_processor 之后、speller 之前：
--   - 读取 schema 中 traditionalize/{option_name,opencc_config,tags}；
--   - 仅当 option_name 为开且上屏发生时惰性加载 Opencc，简体方案零开销；
--   - 以优先级 0 挂接 commit_notifier，在引擎默认 OnCommit 前将待上屏文本转为繁体并上屏。

local kNoop = 2

local M = {}

function M.init(env)
   local config = env.engine.schema.config
   local opt = config:get_string("traditionalize/option_name")
   local cfg = config:get_string("traditionalize/opencc_config")
   env.option_name = (opt and opt ~= "") and opt or "traditionalization"
   env.opencc_config = (cfg and cfg ~= "") and cfg or "s2t.json"

   local tag_list = config:get_list("traditionalize/tags")
   if tag_list and tag_list.size > 0 then
      env.tags = {}
      for i = 0, tag_list.size - 1 do
         local item = tag_list:get_value_at(i)
         if item and item.value and item.value ~= "" then
            env.tags[item.value] = true
         end
      end
   else
      env.tags = { abc = true, number = true, gregorian_to_lunar = true }
   end

   env.opencc = nil
   env.opencc_failed = false
   env.committing = false

   env.commit_conn = env.engine.context.commit_notifier:connect(function(ctx)
      if env.committing or not ctx:get_option(env.option_name) then
         return
      end

      local comp = ctx.composition
      if comp:empty() then
         return
      end

      local seg = comp:back()
      if seg then
         local matched = false
         for tag in pairs(env.tags) do
            if seg:has_tag(tag) then
               matched = true
               break
            end
         end
         if not matched then
            return
         end
      end

      local text = ctx:get_commit_text()
      if not text or text == "" then
         return
      end

      if not env.opencc and not env.opencc_failed then
         local ok, occ = pcall(Opencc, env.opencc_config)
         if ok and occ then
            env.opencc = occ
         else
            env.opencc_failed = true
            return
         end
      end
      if not env.opencc then
         return
      end

      local convert_fn = env.opencc.convert_text or env.opencc.convert
      if not convert_fn then
         return
      end

      local trad = convert_fn(env.opencc, text)
      if trad and trad ~= "" and trad ~= text then
         env.committing = true
         ctx:clear()
         env.engine:commit_text(trad)
         ctx.commit_history:push("trad_commit", trad)
         env.committing = false
      end
   end, 0)
end

function M.func(key, env)
   return kNoop
end

function M.fini(env)
   if env.commit_conn then
      env.commit_conn:disconnect()
      env.commit_conn = nil
   end
   env.opencc = nil
end

return M
