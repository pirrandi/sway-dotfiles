-- The active colorscheme follows the desktop theme (~/.config/scripts/appearance.py).
local function desktop_colorscheme()
  local config = vim.env.XDG_CONFIG_HOME or vim.fn.expand("~/.config")
  local ok, lines = pcall(vim.fn.readfile, config .. "/themes/current/nvim", "", 1)
  return ok and lines[1] or "carbonfox"
end

return {
  { "EdenEast/nightfox.nvim", lazy = true },
  { "catppuccin/nvim", name = "catppuccin", lazy = true },
  { "ellisonleao/gruvbox.nvim", lazy = true },
  { "rose-pine/neovim", name = "rose-pine", lazy = true },
  {
    "LazyVim/LazyVim",
    opts = {
      colorscheme = desktop_colorscheme(),
    },
  },
}
