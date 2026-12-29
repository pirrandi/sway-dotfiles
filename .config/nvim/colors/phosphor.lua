-- Phosphor: carbonfox's highlight groups with the palette of
-- ~/.config/themes/palettes/phosphor.toml (keep both in sync).
require("nightfox").setup({
  options = {
    -- Own cache, so the real carbonfox never loads these colors
    compile_path = vim.fn.stdpath("cache") .. "/nightfox-phosphor",
  },
  palettes = {
    carbonfox = {
      black = "#141a16",
      red = "#dd6460",
      green = "#5fc98a",
      yellow = "#d6b25c",
      blue = "#6ba3c0",
      magenta = "#a98fc4",
      cyan = "#62b8a5",
      white = "#c8d3cc",
      orange = "#d6a25c",
      pink = "#cf8fa6",
      comment = "#66776c",
      bg0 = "#050706",
      bg1 = "#090c0a",
      bg2 = "#0f1411",
      bg3 = "#141a16",
      bg4 = "#26302a",
      fg0 = "#eef4f0",
      fg1 = "#c8d3cc",
      fg2 = "#94a39a",
      fg3 = "#4d5b52",
      sel0 = "#1c2520",
      sel1 = "#2f3f36",
    },
  },
})
-- Not `:colorscheme carbonfox`: Vim ignores it while another one is loading
require("nightfox.config").set_fox("carbonfox")
require("nightfox").load()
vim.g.colors_name = "phosphor"
