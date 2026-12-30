 if status is-interactive
 set -l fastfetch_session_dir "@DOTFILES_DIR@/.wallpaper-theme/fastfetch-sessions"
 command mkdir -p -- "$fastfetch_session_dir"
 set -g __fastfetch_session_file "$fastfetch_session_dir/$fish_pid"
 printf '%s\n' "$fish_pid" > "$__fastfetch_session_file"

 function __fastfetch_session_cleanup --on-event fish_exit
  command rm -f -- "$__fastfetch_session_file"
 end

 function __fastfetch_wallpaper_refresh --on-signal SIGUSR1
  if test -z (commandline -b 2>/dev/null)
   command clear
   command fastfetch
   commandline -f repaint
  else
   set -g __fastfetch_refresh_pending 1
  end
 end

 function __fastfetch_refresh_after_command --on-event fish_postexec
  if set -q __fastfetch_refresh_pending
   set -e __fastfetch_refresh_pending
   command clear
   command fastfetch
  end
 end

 fastfetch
 set fish_greeting

 set -Ux PATH $HOME/.local/bin $PATH

 alias sp='sudo pacman -S'
 alias s='sudo'
 alias nv='nvim'
 alias syu='sudo pacman -Syu'
 alias nanoh='nano ~/.config/hypr/hyprland.conf'
 alias gg='git add .; git commit -m '.'; git push'
end
