# Clipboard

Clipboard requests ("put it in the clipboard", "додай в буфер", "скопіюй") go through
`C:/Users/korov/.claude/scripts/clipboard_html.py`.

- Write an HTML fragment to a scratchpad file and run `python -I clipboard_html.py <fragment.html>`.
  Links as `<a href>`, lists as `<ul><li>`.
- Never `Set-Clipboard` or `clip`: the script puts both HTML and plain text, so links and formatting
  survive a paste into Teams, AzDO or Outlook.
- Read back with `Get-Clipboard` only to check.
