-- Build a colorscheme from carbonfox's highlight groups and another palette.
local M = {}

local accents = { "black", "red", "green", "yellow", "blue", "magenta", "cyan", "white", "orange", "pink" }

---@param name string colorscheme name
---@param palette table<string, string> hex value for every carbonfox palette key
---@param syntax? table<string, string> overrides for nightfox's syntax spec
function M.load(name, palette, syntax)
  local color = require("nightfox.lib.color")
  -- Given only a base, nightfox would keep carbonfox's own bright and dim shades
  for _, key in ipairs(accents) do
    local base = color(palette[key])
    palette[key] = { base = palette[key], bright = base:brighten(8):to_css(), dim = base:brighten(-12):to_css() }
  end
  local config, override = require("nightfox.config"), require("nightfox.override")
  config.reset()
  override.reset()
  require("nightfox").setup({
    -- Own cache, so the real carbonfox never loads these colors
    options = { compile_path = vim.fn.stdpath("cache") .. "/nightfox-" .. name },
    palettes = { carbonfox = palette },
    specs = { carbonfox = { syntax = syntax or {} } },
  })
  -- Not `:colorscheme carbonfox`: Vim ignores it while another one is loading
  config.set_fox("carbonfox")
  require("nightfox").load()
  -- The options are global: leave none behind for a later `:colorscheme carbonfox`
  config.reset()
  override.reset()
  vim.g.colors_name = name
end

return M
